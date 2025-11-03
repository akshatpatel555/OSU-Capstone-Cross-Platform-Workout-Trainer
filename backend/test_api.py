import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import status
from app.main import app

def _client():
    # httpx >=0.28: use ASGITransport to mount the FastAPI app
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")

@pytest.mark.asyncio
async def test_health():
    async with _client() as ac:
        r = await ac.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_login_ok():
    async with _client() as ac:
        r = await ac.post("/auth/login", json={"email": "a@b.com", "password": "pw"})
        assert r.status_code == 200
        body = r.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_login_missing_creds():
    async with _client() as ac:
        r = await ac.post("/auth/login", json={"email": "", "password": ""})
        assert r.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.asyncio
async def test_workouts_flow():
    async with _client() as ac:
        # list
        r1 = await ac.get("/workouts")
        assert r1.status_code == 200
        start_len = len(r1.json())

        # create
        r2 = await ac.post("/workouts", json={
            "title": "Core Strength",
            "minutes": 25,
            "intensity": "low"
        })
        assert r2.status_code == status.HTTP_201_CREATED
        created = r2.json()
        assert created["title"] == "Core Strength"

        # list again
        r3 = await ac.get("/workouts")
        assert r3.status_code == 200
        assert len(r3.json()) == start_len + 1