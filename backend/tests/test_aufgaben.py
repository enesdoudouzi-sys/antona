import pytest
from fastapi.testclient import TestClient

from app.api import aufgaben as aufgaben_api
from app.main import app
from app.models.aufgabe import AufgabeGeneriert, Thema


client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_task_answers():
    with aufgaben_api._antwort_lock:
        aufgaben_api._gespeicherte_antworten.clear()
    yield
    with aufgaben_api._antwort_lock:
        aufgaben_api._gespeicherte_antworten.clear()


def fake_task(_request):
    return AufgabeGeneriert(
        id="task-test-1",
        thema=Thema.einmaleins,
        frage="Was ist 4 mal 2?",
        richtige_antwort="8",
        falsche_antworten=["6", "7", "9"],
        hinweis="Rechne 4 + 4.",
        punkte=10,
    )


def create_task(monkeypatch):
    monkeypatch.setattr(aufgaben_api, "generiere_aufgabe", fake_task)
    return client.post(
        "/aufgaben/generieren",
        json={"thema": "einmaleins", "schwierigkeit": "leicht", "alter": 8},
    )


def test_generated_task_does_not_expose_solution(monkeypatch):
    response = create_task(monkeypatch)
    assert response.status_code == 200
    data = response.json()
    assert "richtige_antwort" not in data
    assert "falsche_antworten" not in data
    assert set(data["antworten"]) == {"6", "7", "8", "9"}


def test_server_checks_answer_and_returns_solution_after_submission(monkeypatch):
    generated = create_task(monkeypatch).json()
    response = client.post(
        "/aufgaben/pruefen",
        json={"aufgabe_id": generated["id"], "antwort": "8"},
    )
    assert response.status_code == 200
    assert response.json()["richtig"] is True
    assert response.json()["punkte"] == 10
    assert response.json()["richtige_antwort"] == "8"


def test_wrong_answer_gets_zero_points(monkeypatch):
    generated = create_task(monkeypatch).json()
    response = client.post(
        "/aufgaben/pruefen",
        json={"aufgabe_id": generated["id"], "antwort": "9"},
    )
    assert response.status_code == 200
    assert response.json()["richtig"] is False
    assert response.json()["punkte"] == 0


def test_answer_check_is_idempotent_but_does_not_allow_a_second_guess(monkeypatch):
    generated = create_task(monkeypatch).json()
    payload = {"aufgabe_id": generated["id"], "antwort": "8"}
    first = client.post("/aufgaben/pruefen", json=payload)
    retry = client.post("/aufgaben/pruefen", json=payload)
    different = client.post(
        "/aufgaben/pruefen",
        json={"aufgabe_id": generated["id"], "antwort": "9"},
    )
    assert retry.status_code == 200
    assert retry.json() == first.json()
    assert different.status_code == 409


def test_unknown_task_is_rejected():
    response = client.post(
        "/aufgaben/pruefen",
        json={"aufgabe_id": "not-a-task", "antwort": "8"},
    )
    assert response.status_code == 404


def test_caller_cannot_supply_the_correct_answer():
    response = client.post(
        "/aufgaben/pruefen",
        json={"aufgabe_id": "task-test-1", "antwort": "8", "richtige_antwort": "8"},
    )
    assert response.status_code == 422
