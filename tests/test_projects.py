def create_user_and_token(client, email):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPassword123",
        },
    )

    return response.json()["access_token"]


def test_create_project(client):
    token = create_user_and_token(
        client,
        "user1@example.com",
    )

    response = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Portfolio",
            "description": "My personal website",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Portfolio"


def test_list_projects(client):
    token = create_user_and_token(
        client,
        "user1@example.com",
    )

    client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Portfolio"},
    )

    response = client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_users_cannot_access_other_projects(client):
    token1 = create_user_and_token(
        client,
        "user1@example.com",
    )

    token2 = create_user_and_token(
        client,
        "user2@example.com",
    )

    project = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token1}"},
        json={"name": "Private Project"},
    )

    project_id = project.json()["id"]

    response = client.get(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token2}"},
    )

    assert response.status_code == 404


def test_update_project(client):
    token = create_user_and_token(
        client,
        "user1@example.com",
    )

    project = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Old Name"},
    )

    project_id = project.json()["id"]

    response = client.patch(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "New Name"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_delete_project(client):
    token = create_user_and_token(
        client,
        "user1@example.com",
    )

    project = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Delete Me"},
    )

    project_id = project.json()["id"]

    response = client.delete(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204

    check = client.get(
        f"/api/v1/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert check.status_code == 404
