def test_create_recipe_returns_201_owned_by_user(client, user_a_headers):
    response = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 4},
        headers=user_a_headers,
    )

    assert response.status_code == 201
    assert response.json()["owner_id"] == 1


def test_create_recipe_without_token_returns_401(client):
    response = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 4},
    )

    assert response.status_code == 401


def test_create_recipe_invalid_input_returns_422(client, user_a_headers):
    empty_title = client.post(
        "/recipes",
        json={"title": "", "servings": 4},
        headers=user_a_headers,
    )
    zero_servings = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 0},
        headers=user_a_headers,
    )

    assert empty_title.status_code == 422
    assert zero_servings.status_code == 422


def test_list_recipes_returns_only_own_newest_first(
    client, user_a_headers, user_b_headers
):
    client.post(
        "/recipes", json={"title": "First", "servings": 2}, headers=user_a_headers
    )
    client.post(
        "/recipes", json={"title": "Second", "servings": 2}, headers=user_a_headers
    )
    client.post(
        "/recipes", json={"title": "B's recipe", "servings": 2}, headers=user_b_headers
    )

    response = client.get("/recipes", headers=user_a_headers)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    titles = [recipe["title"] for recipe in body]
    assert titles == ["Second", "First"]
    owner_ids = [recipe["owner_id"] for recipe in body]
    assert owner_ids == [1, 1]


def test_read_own_recipe_returns_200(client, user_a_headers):
    created = client.post(
        "/recipes", json={"title": "Pasta", "servings": 4}, headers=user_a_headers
    )
    recipe_id = created.json()["id"]

    response = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == recipe_id
    assert body["title"] == "Pasta"


def test_read_missing_recipe_returns_404(client, user_a_headers):
    response = client.get("/recipes/999", headers=user_a_headers)

    assert response.status_code == 404


def test_read_other_users_recipe_returns_404(client, user_a_headers, user_b_headers):
    created = client.post(
        "/recipes", json={"title": "Pasta", "servings": 4}, headers=user_a_headers
    )
    recipe_id = created.json()["id"]

    response = client.get(f"/recipes/{recipe_id}", headers=user_b_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"


def test_delete_other_users_recipe_returns_404_and_keeps_it(
    client, user_a_headers, user_b_headers
):
    created = client.post(
        "/recipes", json={"title": "Pasta", "servings": 4}, headers=user_a_headers
    )
    recipe_id = created.json()["id"]

    b_delete = client.delete(f"/recipes/{recipe_id}", headers=user_b_headers)
    a_read = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    assert b_delete.status_code == 404
    assert a_read.status_code == 200


def test_delete_own_recipe_returns_204_then_404(client, user_a_headers):
    created = client.post(
        "/recipes", json={"title": "Pasta", "servings": 4}, headers=user_a_headers
    )
    recipe_id = created.json()["id"]

    a_delete = client.delete(f"/recipes/{recipe_id}", headers=user_a_headers)
    a_get = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    assert a_delete.status_code == 204
    assert a_get.status_code == 404
