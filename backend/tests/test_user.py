
import os
from importlib import import_module

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["DB_ADDR"] = "localhost"
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
os.environ["DB_NAME"] = "test"

from user_backend.__main__ import app
from user_backend.models.base import Base

user_router = import_module("user_backend.routers.user")

URL = "/api/v1/users"


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    monkeypatch.setattr(user_router, "Database", session_factory)

    with TestClient(app) as test_client:
        yield test_client

    engine.dispose()


def create_user(client, name="Test User"):
    response = client.post(
        f"{URL}/",
        json={
            "name": name,
            "age": 20,
            "male": True,
        },
    )

    assert response.status_code == 201
    return response.json()


def test_get_existed_user(client):
    user_id = create_user(client)

    response = client.get(f"{URL}/{user_id}")

    assert response.status_code == 200
    assert response.json() == {
        "id": user_id,
        "name": "Test User",
        "age": 20,
        "male": True,
    }


def test_get_unexisted_user(client):
    response = client.get(f"{URL}/99999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "User not found"
    }


def test_create_user(client):
    user_id = create_user(client)

    assert isinstance(user_id, int)

    response = client.get(f"{URL}/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Test User"


def test_create_user_invalid_data(client):
    response = client.post(
        f"{URL}/",
        json={"name": "Test User"},
    )

    assert response.status_code == 422


def test_update_user_name(client):
    user_id = create_user(client, "Old Name")

    response = client.put(
        f"{URL}/{user_id}",
        json={"name": "New Name"},
    )

    assert response.status_code == 204

    response = client.get(f"{URL}/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_delete_user(client):
    user_id = create_user(client)

    response = client.delete(
        URL,
        params={"user_id": user_id},
    )

    assert response.status_code == 204
    assert response.content == b""

    response = client.get(f"{URL}/{user_id}")

    assert response.status_code == 404


def test_get_users(client):
    create_user(client, "Ivan")
    create_user(client, "Petr")

    response = client.get(f"{URL}/")

    assert response.status_code == 200
    assert len(response.json()) == 2
