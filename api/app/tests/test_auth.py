from app.security import hash_password, verify_password


def register(client, user=USER):
    return client.post("/auth/register", json=user)


def login(client, user=USER):
    return client.post(
        "/auth/login",
        data={"username": user["email"], "password": user["password"]},
    )

def test_verify_password_accepts_correct_and_rejects_wrong():
    # arrange
    stored_hash = hash_password("testpass123")

    # act and assert
    assert verify_password("testpass123", stored_hash) is True
    assert verify_password("wrongpass", stored_hash) is False


def test_register_returns_201_without_password(client):
    # act
    response = client.post(
        "/auth/register",
        json={"email": "a@example.com", "password": "testpass123", "display_name": "A"},
    )

    # assert
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "a@example.com"
    assert "password" not in body
    assert "password_hash" not in body

def test_register_duplicate_email_returns_409(client):
    # arrange
    user = {"email": "a@example.com", "password": "testpass123", "display_name": "A"}
    client.post("/auth/register", json=user)
    # act
    response = client.post("/auth/register", json=user)
    # assert
    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"

def test_login_returns_token(client):
    user = {"email": "a@example.com", "password": "testpass123", "display_name": "A"}
    client.post("/auth/register", json=user)

    response = client.post(
        "/auth/login",
        data={"username": user["email"], "password": user["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"

def test_register_bad_email_returns_422(client):
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "testpass123", "display_name": "A"},
    )

    assert response.status_code == 422

def test_register_short_password_returns_422(client):
    response = client.post(
        "/auth/register",
        json={"email": "a@example.com", "password": "123", "display_name": "A"},
    )

    assert response.status_code == 422

def test_login_failures_give_identical_401(client):
    user = {"email": "a@example.com", "password": "testpass123", "display_name": "A"}
    client.post("/auth/register", json=user)

    wrong_password = client.post(
        "/auth/login",
        data={"username": user["email"], "password": "wrongpass99"},
    )
    unknown_email = client.post(
        "/auth/login",
        data={"username": "nobody@example.com", "password": "testpass123"},
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()

def test_me_without_token_returns_401(client):
    response = client.get("/auth/me")

    assert response.status_code == 401

def test_me_with_token_returns_user(client):
    user = {"email": "a@example.com", "password": "testpass123", "display_name": "A"}
    client.post("/auth/register", json=user)
    login_response = client.post(
        "/auth/login",
        data={"username": user["email"], "password": user["password"]},
    )
    token = login_response.json()["access_token"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == user["email"]
    assert body["display_name"] == user["display_name"]
    assert "password_hash" not in body
