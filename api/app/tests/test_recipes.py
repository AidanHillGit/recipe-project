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


def test_update_recipe_changes_only_sent_fields(client, user_a_headers):
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "description": "Tomato soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: change only the title
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "New title"},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["description"] == "Tomato soup"
    assert body["servings"] == 4


def test_update_recipe_can_clear_description(client, user_a_headers):
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "description": "Tomato soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: change description to None
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={"description": None},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    body = response.json()
    assert body["description"] is None


def test_update_other_users_recipe_returns_404_and_keeps_it(
    client, user_a_headers, user_b_headers
):
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "description": "Tomato soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: try to change title as b
    change_recipe_b = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "New title"},
        headers=user_b_headers,
    )

    a_get = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    # assert
    assert change_recipe_b.status_code == 404
    body = a_get.json()
    assert body["title"] == "Soup"


def test_update_missing_recipe_returns_404(client, user_a_headers):
    # act: update a missing recipe
    response = client.patch(
        "/recipes/999",
        json={"title": "New title"},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 404


def test_update_recipe_invalid_input_returns_422(client, user_a_headers):
    # arrange: A creates a recipe
    created = client.post(
        "/recipes",
        json={"title": "Soup", "description": "Tomato soup", "servings": 4},
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: send two invalid edits
    bad_servings = client.patch(
        f"/recipes/{recipe_id}",
        json={"servings": 0},
        headers=user_a_headers,
    )
    null_title = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": None},
        headers=user_a_headers,
    )

    # assert
    assert bad_servings.status_code == 422
    assert null_title.status_code == 422


def test_create_recipe_with_ingredients_and_steps(client, user_a_headers):
    # act: create a recipe with 2 ingredients and 2 steps
    response = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": 2, "unit": "cups", "name": "flour"},
                {"name": "salt"},
            ],
            "steps": [{"text": "Mix"}, {"text": "Cook"}],
        },
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 201
    body = response.json()

    names = [ingredient["name"] for ingredient in body["ingredients"]]
    assert names == ["flour", "salt"]
    positions = [ingredient["position"] for ingredient in body["ingredients"]]
    assert positions == [0, 1]

    texts = [step["text"] for step in body["steps"]]
    assert texts == ["Mix", "Cook"]

    salt = body["ingredients"][1]
    assert salt["quantity"] is None
    assert salt["unit"] is None


def test_create_recipe_without_lists_has_empty_lists(client, user_a_headers):
    # act: create a recipe with no ingredients or steps
    response = client.post(
        "/recipes",
        json={"title": "Pancakes", "servings": 2},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 201
    body = response.json()
    assert body["ingredients"] == []
    assert body["steps"] == []


def test_read_recipe_returns_ingredients_in_order(client, user_a_headers):
    # arrange: A creates a recipe with 3 ingredients
    created = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": 3, "unit": "cups", "name": "flour"},
                {"name": "salt"},
                {"name": "brown sugar"},
            ],
        },
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: read it back
    response = client.get(f"/recipes/{recipe_id}", headers=user_a_headers)

    # assert
    assert response.status_code == 200
    names = [ingredient["name"] for ingredient in response.json()["ingredients"]]
    assert names == ["flour", "salt", "brown sugar"]


def test_update_ingredients_replaces_whole_list(client, user_a_headers):
    # arrange: create a recipe with 2 ingredients and 2 steps
    created = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": 2, "unit": "cups", "name": "flour"},
                {"name": "salt"},
            ],
        },
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act: update the list
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={
            "ingredients": [
                {"quantity": 2, "unit": "cups", "name": "sugar"},
            ],
        },
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    names = [ingredient["name"] for ingredient in response.json()["ingredients"]]
    assert names == ["sugar"]


def test_update_title_keeps_ingredients(client, user_a_headers):
    # arrange: create a recipe and ingredients stay on update
    created = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": 2, "unit": "cups", "name": "flour"},
                {"name": "salt"},
            ],
        },
        headers=user_a_headers,
    )
    recipe_id = created.json()["id"]

    # act change the recipe name
    response = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "New title"},
        headers=user_a_headers,
    )

    # assert
    assert response.status_code == 200
    names = [ingredient["name"] for ingredient in response.json()["ingredients"]]
    assert names == ["flour", "salt"]


def test_create_recipe_invalid_ingredient_returns_422(client, user_a_headers):
    # arrange: create a recipe with invalid ingredient
    invalid_name = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": 2, "unit": "cups", "name": ""},
            ],
        },
        headers=user_a_headers,
    )

    invalid_quantity = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "servings": 2,
            "ingredients": [
                {"quantity": -1, "unit": "cups", "name": "flour"},
            ],
        },
        headers=user_a_headers,
    )

    # assert
    assert invalid_name.status_code == 422
    assert invalid_quantity.status_code == 422
