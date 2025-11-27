import json

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.chat_manager import ChatManager
from app.main import app


@pytest.fixture(autouse=True)
def reset_manager(monkeypatch):
    """Give each test a fresh ChatManager so history is clean."""
    fresh_manager = ChatManager(history_limit=10)
    monkeypatch.setattr(main_module, "manager", fresh_manager)
    return fresh_manager


@pytest.fixture
def client():
    return TestClient(app)


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_history_starts_empty(client):
    response = client.get("/history")
    assert response.status_code == 200
    assert response.json() == []


def test_websocket_broadcasts_to_all_and_records_history(client):
    with client.websocket_connect("/ws?username=Alice") as alice:
        # System message announcing Alice joined.
        join_alice = alice.receive_json()
        assert join_alice["type"] == "system"

        with client.websocket_connect("/ws?username=Bob") as bob:
            # Bob gets his join message; Alice hears Bob joined.
            join_bob = bob.receive_json()
            notify_alice = alice.receive_json()
            assert join_bob["type"] == notify_alice["type"] == "system"

            # Alice sends a chat message to everyone.
            alice.send_text(json.dumps({"user": "Alice", "content": "Hello Bob"}))
            msg_alice = alice.receive_json()
            msg_bob = bob.receive_json()

            assert msg_alice["type"] == msg_bob["type"] == "message"
            assert msg_bob["content"] == "Hello Bob"
            assert msg_bob["user"] == "Alice"

    history = client.get("/history")
    assert history.status_code == 200
    body = history.json()
    assert len(body) >= 3  # joins + message (+ disconnect events)
    assert any(event["type"] == "message" and event["content"] == "Hello Bob" for event in body)


def test_invalid_payload_returns_system_warning(client):
    with client.websocket_connect("/ws?username=Alice") as ws:
        ws.receive_json()  # Alice join system message
        ws.send_text("not json")
        warning = ws.receive_json()
        assert warning["type"] == "system"
        assert "valid JSON" in warning["content"]
