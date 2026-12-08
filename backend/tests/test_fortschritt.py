import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.api import aufgaben as aufgaben_api
from app.main import app
from app.models.aufgabe import AufgabeGeneriert, Thema

client = TestClient(app)
USER_A = "11111111-1111-4111-8111-111111111111"
USER_B = "22222222-2222-4222-8222-222222222222"
TOKENS = {"alice-token": USER_A, "bob-token": USER_B}


class FakeResponse:
    def __init__(self, status_code, data=None):
        self.status_code = status_code
        self.content = json.dumps(data).encode() if data is not None else b""
        self._data = data

    @property
    def is_success(self):
        return 200 <= self.status_code < 300

    def json(self):
        return self._data


@pytest.fixture
def fake_supabase(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "private-test-key")
    progress_rows = []
    adaptive_rows = []
    rest_requests = []

    def fake_get(url, *, headers, timeout):
        assert url == "https://example.supabase.co/auth/v1/user"
        assert headers["apikey"] == "public-test-key"
        token = headers["Authorization"].removeprefix("Bearer ")
        if token not in TOKENS:
            return FakeResponse(401, {"message": "invalid token"})
        return FakeResponse(200, {"id": TOKENS[token]})

    def fake_request(method, url, *, headers, params=None, json=None, timeout):
        assert headers["apikey"] == "private-test-key"
        assert headers["Authorization"] == "Bearer private-test-key"
        rest_requests.append((method, url, params, json))
        if url.endswith("/progress_entries"):
            rows = progress_rows
        elif url.endswith("/adaptive_performance"):
            rows = adaptive_rows
        else:
            raise AssertionError(f"Unexpected Supabase table: {url}")

        if method == "POST":
            rows.extend(json)
            return FakeResponse(201)

        assert method == "GET"
        user_filter = params["user_id"].removeprefix("eq.")
        profile_filter = params["profile_name"].removeprefix('eq."').removesuffix('"')
        selected = [
            row for row in rows
            if row["user_id"] == user_filter and row["profile_name"] == profile_filter
        ]
        if params["order"] == "created_at.desc":
            selected.reverse()
        offset = int(params["offset"])
        limit = int(params["limit"])
        selected = selected[offset:offset + limit]
        return FakeResponse(200, selected)

    monkeypatch.setattr(auth.httpx, "get", fake_get)
    monkeypatch.setattr(auth.httpx, "request", fake_request)
    with aufgaben_api._antwort_lock:
        aufgaben_api._gespeicherte_antworten.clear()
    yield progress_rows, adaptive_rows, rest_requests
    with aufgaben_api._antwort_lock:
        aufgaben_api._gespeicherte_antworten.clear()


def headers(token="alice-token"):
    return {"Authorization": f"Bearer {token}"}


def test_progress_is_persisted_and_only_visible_to_authenticated_owner(fake_supabase):
    progress_rows, _, rest_requests = fake_supabase
    payload = {
        "profil_name": "Mila",
        "thema": "einmaleins",
        "richtig": True,
        "punkte": 10,
        "schwierigkeit": "leicht",
    }

    assert client.post("/fortschritt/", json=payload).status_code == 401
    saved = client.post("/fortschritt/", json=payload, headers=headers())
    assert saved.status_code == 200
    assert progress_rows[0]["user_id"] == USER_A

    own = client.get("/fortschritt/Mila", headers=headers())
    foreign = client.get("/fortschritt/Mila", headers=headers("bob-token"))
    assert own.status_code == 200
    assert own.json()["gesamt_aufgaben"] == 1
    assert own.json()["gesamt_punkte"] == 10
    assert own.json()["eintraege"] == [{
        "profil_name": "Mila",
        "thema": "einmaleins",
        "richtig": True,
        "punkte": 10,
        "schwierigkeit": "leicht",
    }]
    assert foreign.status_code == 200
    assert foreign.json()["gesamt_aufgaben"] == 0
    get_requests = [request for request in rest_requests if request[0] == "GET"]
    assert [request[2]["user_id"] for request in get_requests] == [
        f"eq.{USER_A}",
        f"eq.{USER_B}",
    ]
    assert all(request[2]["profile_name"] == 'eq."Mila"' for request in get_requests)


def test_client_cannot_assign_progress_to_another_user(fake_supabase):
    payload = {
        "profil_name": "Mila",
        "thema": "einmaleins",
        "richtig": True,
        "punkte": 10,
        "schwierigkeit": "leicht",
        "user_id": USER_B,
    }
    response = client.post("/fortschritt/", json=payload, headers=headers())
    assert response.status_code == 422
    assert fake_supabase[0] == []


def test_invalid_supabase_token_is_rejected(fake_supabase):
    response = client.get("/fortschritt/Mila", headers=headers("forged-token"))
    assert response.status_code == 401
    assert fake_supabase[2] == []


def test_missing_supabase_configuration_fails_closed(fake_supabase, monkeypatch):
    monkeypatch.delenv("SUPABASE_ANON_KEY")
    auth_unconfigured = client.get("/fortschritt/Mila", headers=headers())
    assert auth_unconfigured.status_code == 503

    monkeypatch.setenv("SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY")
    database_unconfigured = client.post(
        "/fortschritt/",
        headers=headers(),
        json={
            "profil_name": "Mila",
            "thema": "einmaleins",
            "richtig": True,
            "punkte": 10,
        },
    )
    assert database_unconfigured.status_code == 503


@pytest.mark.parametrize(
    ("method", "path", "kwargs"),
    [
        ("get", "/fortschritt/Mila", {}),
        ("post", "/fortschritt/", {
            "json": {
                "profil_name": "Mila",
                "thema": "einmaleins",
                "richtig": True,
                "punkte": 10,
            },
        }),
        ("get", "/aufgaben/spaced-repetition/Mila", {}),
        ("post", "/aufgaben/fortschritt-intern/Mila/einmaleins?richtig=true", {}),
        ("post", "/aufgaben/adaptiv", {
            "json": {"profil_name": "Mila", "thema": "einmaleins"},
        }),
    ],
)
def test_all_progress_and_adaptive_routes_require_identity(
    fake_supabase, method, path, kwargs
):
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == 401
    assert fake_supabase[2] == []


def test_internal_performance_and_adaptive_reads_are_user_scoped(
    fake_supabase, monkeypatch
):
    _, adaptive_rows, _ = fake_supabase
    for correct in ("true", "true", "true"):
        response = client.post(
            f"/aufgaben/fortschritt-intern/Mila/einmaleins?richtig={correct}",
            headers=headers(),
        )
        assert response.status_code == 200

    own = client.get("/aufgaben/spaced-repetition/Mila", headers=headers())
    foreign = client.get(
        "/aufgaben/spaced-repetition/Mila", headers=headers("bob-token")
    )
    assert own.json()["thema"] == "einmaleins"
    assert foreign.json()["thema"] == Thema.addition_ohne.value

    bob_write = client.post(
        "/aufgaben/fortschritt-intern/Mila/subtraktion_mit_ueberschreitung?richtig=false",
        headers=headers("bob-token"),
    )
    assert bob_write.status_code == 200
    bob_topic = client.get(
        "/aufgaben/spaced-repetition/Mila", headers=headers("bob-token")
    )
    assert bob_topic.json()["thema"] == "subtraktion_mit_ueberschreitung"
    assert client.get("/aufgaben/spaced-repetition/Mila", headers=headers()).json()[
        "thema"
    ] == "einmaleins"
    assert {row["user_id"] for row in adaptive_rows} == {USER_A, USER_B}

    generated_difficulties = []

    def fake_task(request):
        generated_difficulties.append(request.schwierigkeit.value)
        return AufgabeGeneriert(
            id=str(uuid4()),
            thema=request.thema,
            frage="Was ist 4 mal 2?",
            richtige_antwort="8",
            falsche_antworten=["6", "7", "9"],
            hinweis="Rechne 4 + 4.",
            punkte=10,
        )

    monkeypatch.setattr(aufgaben_api, "generiere_aufgabe", fake_task)
    adaptive_payload = {"profil_name": "Mila", "thema": "einmaleins"}
    assert client.post(
        "/aufgaben/adaptiv", json=adaptive_payload, headers=headers()
    ).status_code == 200
    assert client.post(
        "/aufgaben/adaptiv",
        json=adaptive_payload,
        headers=headers("bob-token"),
    ).status_code == 200
    assert generated_difficulties == ["schwer", "leicht"]
