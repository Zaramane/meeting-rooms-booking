from __future__ import annotations

import pytest

DATE = "2026-06-15"


async def login(client, username: str, password: str) -> str:
    resp = await client.post(
        "/auth/login", data={"username": username, "password": password}
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_login_and_me(client):
    token = await login(client, "emp1", "pass1")
    resp = await client.get("/auth/me", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["username"] == "emp1"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    resp = await client.post(
        "/auth/login", data={"username": "emp1", "password": "WRONG"}
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_protected_requires_token(client):
    resp = await client.get("/rooms")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_availability_flow(client, seeded):
    token = await login(client, "emp1", "pass1")
    resp = await client.get(
        "/rooms/availability",
        params={"date": DATE},
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    rooms = resp.json()
    assert rooms[0]["slots"][0]["is_available"] is True


@pytest.mark.asyncio
async def test_booking_lifecycle(client, seeded):
    token = await login(client, "emp1", "pass1")
    slot_id = seeded["slots"][0]

    # создаём бронь
    resp = await client.post(
        "/bookings",
        json={"slot_id": slot_id, "booking_date": DATE},
        headers=auth_header(token),
    )
    assert resp.status_code == 201, resp.text
    booking_id = resp.json()["id"]

    # слот стал недоступен
    resp = await client.get(
        "/rooms/availability",
        params={"date": DATE},
        headers=auth_header(token),
    )
    slots = resp.json()[0]["slots"]
    booked = next(s for s in slots if s["slot_id"] == slot_id)
    assert booked["is_available"] is False

    # отмена своей брони
    resp = await client.delete(
        f"/bookings/{booking_id}", headers=auth_header(token)
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_double_booking_returns_409(client, seeded):
    slot_id = seeded["slots"][0]
    t1 = await login(client, "emp1", "pass1")
    t2 = await login(client, "emp2", "pass2")

    r1 = await client.post(
        "/bookings",
        json={"slot_id": slot_id, "booking_date": DATE},
        headers=auth_header(t1),
    )
    assert r1.status_code == 201
    r2 = await client.post(
        "/bookings",
        json={"slot_id": slot_id, "booking_date": DATE},
        headers=auth_header(t2),
    )
    assert r2.status_code == 409


@pytest.mark.asyncio
async def test_employee_cannot_cancel_others_via_api(client, seeded):
    slot_id = seeded["slots"][0]
    t1 = await login(client, "emp1", "pass1")
    t2 = await login(client, "emp2", "pass2")

    r1 = await client.post(
        "/bookings",
        json={"slot_id": slot_id, "booking_date": DATE},
        headers=auth_header(t1),
    )
    booking_id = r1.json()["id"]

    r2 = await client.delete(
        f"/bookings/{booking_id}", headers=auth_header(t2)
    )
    assert r2.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_cancel_any_via_api(client, seeded):
    slot_id = seeded["slots"][0]
    t_emp = await login(client, "emp1", "pass1")
    t_admin = await login(client, "admin", "admin")

    r1 = await client.post(
        "/bookings",
        json={"slot_id": slot_id, "booking_date": DATE},
        headers=auth_header(t_emp),
    )
    booking_id = r1.json()["id"]

    r2 = await client.delete(
        f"/bookings/{booking_id}", headers=auth_header(t_admin)
    )
    assert r2.status_code == 204


@pytest.mark.asyncio
async def test_employee_cannot_create_room(client, seeded):
    token = await login(client, "emp1", "pass1")
    resp = await client.post(
        "/rooms",
        json={"name": "New", "capacity": 5},
        headers=auth_header(token),
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_create_room(client, seeded):
    token = await login(client, "admin", "admin")
    resp = await client.post(
        "/rooms",
        json={"name": "New", "capacity": 5},
        headers=auth_header(token),
    )
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_my_bookings_isolation(client, seeded):
    """emp1 видит только свои бронирования, не emp2."""
    slot1, slot2 = seeded["slots"][0], seeded["slots"][1]
    t1 = await login(client, "emp1", "pass1")
    t2 = await login(client, "emp2", "pass2")

    await client.post(
        "/bookings",
        json={"slot_id": slot1, "booking_date": DATE},
        headers=auth_header(t1),
    )
    await client.post(
        "/bookings",
        json={"slot_id": slot2, "booking_date": DATE},
        headers=auth_header(t2),
    )

    r1 = await client.get("/bookings", headers=auth_header(t1))
    assert len(r1.json()) == 1
    assert r1.json()[0]["slot_id"] == slot1
