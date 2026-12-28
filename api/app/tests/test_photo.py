import io

from PIL import Image

from app.photos import MAX_UPLOAD_BYTES


def make_image(width=10, height=10):
    """Return the bytes of a small PNG image, for upload tests."""
    image = Image.new("RGB", size=(width, height))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")

    data = buffer.getvalue()

    return data


def test_new_recipe_has_no_photo(client, user_a_headers):
    # act: create a recipe the normal way
    response = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 201
    assert response.json()["photo_url"] is None


def test_upload_photo_sets_photo_url(client, user_a_headers):
    """Add photo to a recipe made by a"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: upload a photo to it
    response = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    assert response.json()["photo_url"] == f"/recipes/{recipe_id}/photo"


def test_upload_not_an_image_returns_422(client, user_a_headers):
    """Incorrect format returns 422"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: upload pretends to be a .JPEG
    response = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("cat.jpg", b"hello", "image/jpeg")},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 422


def test_upload_too_large_returns_413(client, user_a_headers):
    """Create an image that is too large"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: upload over the byte limit
    too_big = b"0" * (MAX_UPLOAD_BYTES + 1)
    response = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", too_big, "image/png")},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 413


def test_upload_to_other_users_recipe_returns_404(
    client,
    user_a_headers,
    user_b_headers,
):
    """B uploads to A's recipe returns 404"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: upload a photo as B to A's recipe
    upload_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_b_headers,
    )

    a_read = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    # assert
    assert upload_image.status_code == 404
    assert a_read.json()["photo_url"] is None


def test_upload_without_token_returns_401(client, user_a_headers):
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: upload a photo without a header
    response = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
    )

    a_read = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    # assert
    assert response.status_code == 401
    assert a_read.json()["photo_url"] is None


def test_large_image_is_resized(client, user_a_headers, media_dir):
    """A big image is accepted and shrunk to fit 1600 pixels"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: create a file ovre the 1600 pixels and shrink
    large_file = make_image(3000, 1000)

    response = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", large_file, "image/png")},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200

    files = list(media_dir.iterdir())
    assert len(files) == 1

    saved = Image.open(files[0])
    assert saved.size == (1600, 533)
    assert saved.format == "JPEG"


def test_replacing_photo_deletes_old_file(client, user_a_headers, media_dir):
    """Add an image and then replace and confirm the file is gone"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    first_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    second_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    assert first_image.status_code == 200
    assert second_image.status_code == 200

    files = list(media_dir.iterdir())
    assert len(files) == 1


def test_get_photo_returns_jpeg(client, user_a_headers):
    """Get a photo from a users recipe and return jpg"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    add_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    # act: read the image
    read_image = client.get(
        f"/recipes/{recipe_id}/photo",
        headers=user_a_headers,
    )

    # assert
    assert add_image.status_code == 200
    assert read_image.status_code == 200

    assert read_image.headers["content-type"] == "image/jpeg"

    image = Image.open(io.BytesIO(read_image.content))
    assert image.format == "JPEG"


def test_get_other_users_photo_returns_404(
    client,
    user_a_headers,
    user_b_headers,
):
    """Get a photo from A as B"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    add_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    # act: read user A's image as B
    read_image = client.get(
        f"/recipes/{recipe_id}/photo",
        headers=user_b_headers,
    )

    # assert
    assert add_image.status_code == 200
    assert read_image.status_code == 404
    assert read_image.json()["detail"] == "Recipe not found"


def test_get_photo_when_none_returns_404(client, user_a_headers):
    """Get a photo from recipe with A when there is no photo"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: read user A's image with no image
    read_image = client.get(
        f"/recipes/{recipe_id}/photo",
        headers=user_a_headers,
    )

    assert read_image.status_code == 404
    assert read_image.json()["detail"] == "Photo not found"


def test_delete_photo_removes_it(client, user_a_headers, media_dir):
    """Remove a photo as user A"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    add_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    # Delete as A, then get as A
    delete_image = client.delete(
        f"/recipes/{recipe_id}/photo",
        headers=user_a_headers,
    )

    get_image = client.get(
        f"/recipes/{recipe_id}/photo",
        headers=user_a_headers,
    )

    # assert
    assert add_image.status_code == 200
    assert delete_image.status_code == 204
    assert get_image.status_code == 404

    files = list(media_dir.iterdir())
    assert len(files) == 0


def test_deleting_recipe_deletes_its_photo(client, user_a_headers, media_dir):
    """Delete a recipe and see if the photo is there"""
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    add_image = client.put(
        f"/recipes/{recipe_id}/photo",
        files={"file": ("photo.png", make_image(), "image/png")},
        headers=user_a_headers,
    )

    # act: delete recipe, and see if the photo is there
    delete_recipe = client.delete(
        f"/recipes/{recipe_id}",
        headers=user_a_headers,
    )

    # assert
    assert add_image.status_code == 200
    assert delete_recipe.status_code == 204

    files = list(media_dir.iterdir())
    assert len(files) == 0
