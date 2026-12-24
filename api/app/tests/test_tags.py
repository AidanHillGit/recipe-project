def test_create_recipe_with_tags_returns_them_sorted(client, user_a_headers):
    # act: create a recipe with messy tag names
    response = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["Quick", " dinner "]},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 201
    names = [tag["name"] for tag in response.json()["tags"]]
    assert names == ["dinner", "quick"]


def test_duplicate_tag_names_saved_once(client, user_a_headers):
    # act: create a recipe with duplicate tag names
    response = client.post(
        "/recipes",
        json={
            "title": "Pasta",
            "servings": 2,
            "tags": ["For Two", "quick", " dinner ", "Quick"],
        },
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 201
    names = [tag["name"] for tag in response.json()["tags"]]
    assert names == ["dinner", "for two", "quick"]


def test_same_tag_on_two_recipes_is_one_tag(client, user_a_headers):
    # act: create two recipes with the same tag
    recipe_one = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["Quick", " dinner "]},
        headers=user_a_headers,
    )

    recipe_two = client.post(
        "/recipes",
        json={"title": "Salad", "servings": 2, "tags": ["Quick", " dinner "]},
        headers=user_a_headers,
    )

    # assert
    assert recipe_one.status_code == 201
    assert recipe_two.status_code == 201

    ids_one = [tag["id"] for tag in recipe_one.json()["tags"]]
    ids_two = [tag["id"] for tag in recipe_two.json()["tags"]]
    assert ids_one == ids_two


def test_update_tags_replaces_list(client, user_a_headers):
    # arrange: create recipe with dinner tag
    recipe = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": [" dinner "]},
        headers=user_a_headers,
    )
    recipe_id = recipe.json()["id"]

    # act: replace the dinner tag with quick
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={"tags": ["quick"]},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    names = [tag["name"] for tag in response.json()["tags"]]
    assert names == ["quick"]


def test_update_title_keeps_tags(client, user_a_headers):
    # arrange: create recipe
    recipe = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": [" dinner ", "quick"]},
        headers=user_a_headers,
    )
    recipe_id = recipe.json()["id"]

    # act: change the title
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "New title"},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    names = [tag["name"] for tag in response.json()["tags"]]
    assert names == ["dinner", "quick"]


def test_invalid_tags_return_422(client, user_a_headers):
    # act: 3 recipes with improper tags
    recipe_spaces = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["   "]},
        headers=user_a_headers,
    )

    recipe_long_tag = client.post(
        "/recipes",
        json={
            "title": "Chicken",
            "servings": 2,
            "tags": ["abcdefghijklmnopqrstuvwxyzOOOOO"],
        },
        headers=user_a_headers,
    )

    recipe_too_many_tags = client.post(
        "/recipes",
        json={
            "title": "Pie",
            "servings": 2,
            "tags": [
                "One",
                "two",
                "three",
                "four",
                "five",
                "six",
                "seven",
                "eight",
                "nine",
                "ten",
                "eleven",
            ],
        },
        headers=user_a_headers,
    )

    # assert
    assert recipe_spaces.status_code == 422
    assert recipe_long_tag.status_code == 422
    assert recipe_too_many_tags.status_code == 422


def test_list_recipes_filters_by_tag(client, user_a_headers):
    # arrange: A creates one dinner recipe and one dessert recipe
    client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["dinner"]},
        headers=user_a_headers,
    )
    client.post(
        "/recipes",
        json={"title": "Cookies", "servings": 12, "tags": ["dessert"]},
        headers=user_a_headers,
    )

    # act: ask only for dinner recipes
    response = client.get("/recipes?tag=dinner", headers=user_a_headers)

    # assert
    assert response.status_code == 200
    titles = [recipe["title"] for recipe in response.json()]
    assert titles == ["Pasta"]


def test_tag_filter_ignores_case(client, user_a_headers):
    # arrange: create dinner recipe
    client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["dinner"]},
        headers=user_a_headers,
    )

    # act: ask for Dinner tag
    response = client.get("/recipes?tag=Dinner", headers=user_a_headers)

    # assert
    assert response.status_code == 200
    titles = [recipe["title"] for recipe in response.json()]
    assert titles == ["Pasta"]


def test_tag_filter_only_returns_own_recipes(client, user_a_headers, user_b_headers):
    # arrange: users A and B each create a recipe tagged dinner
    a_recipe = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["dinner"]},
        headers=user_a_headers,
    )
    b_recipe = client.post(
        "/recipes",
        json={"title": "Chicken", "servings": 2, "tags": ["dinner"]},
        headers=user_b_headers,
    )

    # act: A filters by dinner
    response = client.get("/recipes?tag=dinner", headers=user_a_headers)

    # assert: A sees only their own recipe
    assert response.status_code == 200
    titles = [recipe["title"] for recipe in response.json()]
    assert titles == ["Pasta"]

    # assert: A and B each got their own "dinner" tag
    a_tag_id = a_recipe.json()["tags"][0]["id"]
    b_tag_id = b_recipe.json()["tags"][0]["id"]
    assert a_tag_id != b_tag_id


def test_list_tags_returns_own_tags_in_order(client, user_a_headers, user_b_headers):
    # arrange: A tags a recipe quick and dinner; B tags one breakfast
    client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 2, "tags": ["quick", "dinner"]},
        headers=user_a_headers,
    )
    client.post(
        "/recipes",
        json={"title": "Pancakes", "servings": 2, "tags": ["breakfast"]},
        headers=user_b_headers,
    )

    # act: A lists their tags
    response = client.get("/tags", headers=user_a_headers)

    # assert
    assert response.status_code == 200
    names = [tag["name"] for tag in response.json()]
    assert names == ["dinner", "quick"]


def test_list_tags_without_token_returns_401(client):
    response = client.get("/tags")

    # assert
    assert response.status_code == 401


def test_deleting_recipe_keeps_tag(client, user_a_headers):
    # arrange: create and delete a recipe
    created = client.post(
        "/recipes",
        json={"title": "Pasta", "servings": 4, "tags": ["dinner"]},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    a_delete = client.delete(f"/recipes/{recipe_id}", headers=user_a_headers)
    a_get = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    response = client.get("/tags", headers=user_a_headers)

    # assert
    assert a_delete.status_code == 204
    assert a_get.status_code == 404
    assert response.status_code == 200
    names = [tag["name"] for tag in response.json()]
    assert names == ["dinner"]
