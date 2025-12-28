from unittest.mock import AsyncMock
import pytest
from sqlalchemy import select

from src.entity.models import User
from tests.conftest import TestingSessionLocal
from src.conf import messages
from src.services.email import send_email
from main import app


user_data = {"username": "wolf", "email": "wolf@gmail.com", "password": "12345678"}


@pytest.mark.anyio
async def test_signup(client, monkeypatch):
    mock_send_email = AsyncMock()
    monkeypatch.setattr("src.services.email.send_email", mock_send_email)
    response = await client.post("/api/auth/signup", json=user_data)
    
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["username"] == user_data["username"]
    assert data["email"] == user_data["email"]
    assert "password" not in data
    assert "avatar" in data


@pytest.mark.anyio
async def test_repeat_signup(client, monkeypatch):
    mock_send_email = AsyncMock()
    monkeypatch.setattr("src.services.email.send_email", mock_send_email)
    response = await client.post("/api/auth/signup", json=user_data)
    
    assert response.status_code == 409, response.text
    data = response.json()
    assert data["detail"] == messages.ACCOUNT_EXIST


@pytest.mark.anyio
async def test_not_confirmed_login(client, monkeypatch):
    mock_send_email = AsyncMock()
    monkeypatch.setattr("src.services.email.send_email", mock_send_email)
    response = await client.post(
        "/api/auth/login",
        data={
            "username": user_data.get("email"),
            "password": user_data.get("password"),
        },
    )
    
    assert response.status_code == 401, response.text
    data = response.json()
    assert data["detail"] == messages.EMAIL_NOT_CONFIRMED


@pytest.mark.anyio
async def test_login(client):
    async with TestingSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == user_data["email"])
        )
        user = result.scalar_one()
        user.confirmed = True
        await session.commit()

    response = await client.post(
        "/api/auth/login",
        data={
            "username": user_data["email"],
            "password": user_data["password"],
        },
    )

    assert response.status_code == 200, response.text
    data = response.json()

    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_wrong_password_login(client):
    response = await client.post(
        "/api/auth/login",
        data={
            "username": user_data["email"],
            "password": "password",  
        },
    )

    assert response.status_code == 401, response.text
    data = response.json()
    assert data["detail"] == messages.INVALID_PASSWORD


@pytest.mark.anyio
async def test_wrong_email_login(client):
    response = await client.post(
        "/api/auth/login",
        data={
            "username": "email",  
            "password": user_data["password"],
        },
    )

    assert response.status_code == 401, response.text
    data = response.json()
    assert data["detail"] == messages.INVALID_EMAIL


@pytest.mark.anyio
async def test_validation_error_login(client):
    response = await client.post(
        "/api/auth/login",
        data={
            "password": user_data["password"],
        },
    )

    assert response.status_code == 422, response.text
    data = response.json()
    assert "detail" in data
