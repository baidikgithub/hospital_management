from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from src import main
from src.config.settings import _database_url
from src.modules.queues import service as queue_service


def register(api, n=1, department_id=1, **overrides):
    body = {"name": f"Patient {n}", "phone": f"98765{n:05d}", "department_id": department_id}
    return api.post("/api/tokens", json=body | overrides)


def act(api, headers, token_id, action, department_id=1):
    return api.post(f"/api/queues/{department_id}/tokens/{token_id}/{action}", headers=headers)


def call_next(api, headers, counter="1", department_id=1):
    return api.post(
        f"/api/queues/{department_id}/call-next", headers=headers, json={"counter": counter}
    )


def test_full_visit(api, login):
    staff = login("staff")
    created = register(api)
    assert created.status_code == 201
    link = f"/api/tokens/{created.json()['token']['access_code']}"
    assert api.get(link).json()["people_ahead"] == 0

    token = call_next(api, staff, " room 2 ").json()
    seen = api.get(link).json()
    assert (seen["status"], seen["counter"]) == ("called", "ROOM 2")

    assert act(api, staff, token["id"], "start").json()["status"] == "serving"
    assert act(api, staff, token["id"], "complete").json()["status"] == "completed"
    assert api.get(link).json()["status"] == "completed"


def test_duplicate_registration_returns_200_and_the_same_token(api):
    first, second = register(api), register(api)
    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["outcome"] == "existing"
    assert second.json()["token"]["label"] == first.json()["token"]["label"]


def test_no_show_and_rejoin_from_the_phone(api, login):
    staff = login("staff")
    code = register(api).json()["token"]["access_code"]
    token = call_next(api, staff).json()
    assert act(api, staff, token["id"], "no-show").json()["status"] == "no_show"
    assert api.get("/api/queues").json()[0]["department"]
    rejoined = api.post(f"/api/tokens/{code}/rejoin")
    assert rejoined.json()["status"] == "waiting"
    assert api.post(f"/api/tokens/{code}/rejoin").status_code == 409


def test_simultaneous_registrations_get_distinct_numbers(api):
    with ThreadPoolExecutor(16) as pool:
        responses = list(pool.map(lambda n: register(api, n), range(40)))
    assert {r.status_code for r in responses} == {201}
    labels = {r.json()["token"]["label"] for r in responses}
    assert labels == {f"GEN-{n:03d}" for n in range(1, 41)}


def test_double_tap_makes_one_token(api):
    with ThreadPoolExecutor(10) as pool:
        responses = list(pool.map(lambda _: register(api), range(10)))
    assert sorted(r.status_code for r in responses) == [200] * 9 + [201]
    assert len({r.json()["token"]["access_code"] for r in responses}) == 1


def test_counters_calling_at_once_never_share_a_patient(api, login):
    staff = login("staff")
    for n in range(8):
        register(api, n)
    with ThreadPoolExecutor(8) as pool:
        called = list(pool.map(lambda c: call_next(api, staff, str(c)).json()["label"], range(8)))
    assert len(set(called)) == 8


def test_double_clicks_count_once(api, login):
    staff = login("staff")
    register(api)
    token = call_next(api, staff).json()
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda _: act(api, staff, token["id"], "no-show").status_code, range(6)))
    assert sorted(codes) == [200] + [409] * 5


def test_cancelling_and_calling_at_once_never_both_win(api, login):
    staff = login("staff")
    for n in range(8):
        code = register(api, n).json()["token"]["access_code"]
        with ThreadPoolExecutor(2) as pool:
            cancelled = pool.submit(lambda: api.post(f"/api/tokens/{code}/cancel").status_code)
            called = pool.submit(lambda c=str(n): call_next(api, staff, c).status_code)
            assert sorted([cancelled.result(), called.result()]) == [200, 409]


def test_new_patient_in_two_departments_at_once(api):
    for n in range(5):
        with ThreadPoolExecutor(5) as pool:
            codes = list(pool.map(lambda d: register(api, n, d).status_code, range(1, 6)))
        assert codes == [201] * 5


def test_public_screen_has_no_personal_details(api, login):
    register(api, name="Asha Rao", phone="9876543210")
    register(api, 2)
    call_next(api, login("staff"))
    body = api.get("/api/queues").text
    assert "Asha" not in body and "9876543210" not in body


def test_websocket_announces_changes(api):
    with api.websocket_connect("/ws/queues") as socket:
        assert socket.receive_json() == {"type": "connected"}
        register(api, department_id=2)
        assert socket.receive_json() == {"type": "queue_changed", "department_id": 2}


@pytest.mark.parametrize(
    "bad",
    [{"phone": "123"}, {"phone": "not a phone"}, {"name": " "}, {"name": "..."}, {"department_id": "x"}],
)
def test_invalid_registration(api, bad):
    response = register(api, **bad)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_unknown_department_and_token(api):
    assert register(api, department_id=999).status_code == 404
    assert api.get("/api/tokens/nope").status_code == 404


# --- access control


def test_wrong_password(api):
    response = api.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert response.status_code == 401


def test_roles(api, login):
    staff = login("staff")
    assert api.get("/api/queues/1/staff").status_code == 401
    assert call_next(api, {}).status_code == 401
    for path in ("/api/reports/daily", "/api/reports/daily.csv", "/api/users", "/api/departments/all"):
        assert api.get(path).status_code == 401
        assert api.get(path, headers=staff).status_code == 403


def test_logout_ends_the_session(api, login):
    staff = login("staff")
    assert api.post("/api/auth/logout", headers=staff).status_code == 204
    assert api.get("/api/auth/me", headers=staff).status_code == 401


def test_staff_stay_in_their_department(api, login):
    admin = login("admin")
    account = {"username": "Meera", "full_name": "Meera", "password": "secret-pass", "department_id": 2}
    assert api.post("/api/users", headers=admin, json=account).status_code == 201
    assert api.post("/api/users", headers=admin, json=account).status_code == 409

    nurse = login("meera", "secret-pass")
    register(api, 1, department_id=1)
    token = call_next(api, admin, department_id=1).json()
    assert api.get("/api/queues/2/staff", headers=nurse).status_code == 200
    assert api.get("/api/queues/1/staff", headers=nurse).status_code == 403
    assert act(api, nurse, token["id"], "start", department_id=1).status_code == 403
    # Naming their own department does not reach a token from another one.
    assert act(api, nurse, token["id"], "start", department_id=2).status_code == 404


def test_disabling_an_account_signs_it_out(api, login):
    admin, staff = login("admin"), login("staff")
    users = {u["username"]: u["id"] for u in api.get("/api/users", headers=admin).json()}
    off = {"active": False}
    assert api.patch(f"/api/users/{users['staff']}", headers=admin, json=off).status_code == 200
    assert api.get("/api/auth/me", headers=staff).status_code == 401
    assert api.patch(f"/api/users/{users['admin']}", headers=admin, json=off).status_code == 409


# --- admin


def test_manage_departments(api, login):
    admin = login("admin")
    new = api.post("/api/departments", headers=admin, json={"code": "der", "name": "Dermatology"})
    assert (new.status_code, new.json()["code"]) == (201, "DER")
    clash = api.post("/api/departments", headers=admin, json={"code": "DRM", "name": "dermatology"})
    assert clash.status_code == 409

    api.patch(f"/api/departments/{new.json()['id']}", headers=admin, json={"active": False})
    assert "DER" not in [d["code"] for d in api.get("/api/departments").json()]
    assert register(api, department_id=new.json()["id"]).json()["error"]["code"] == "department_closed"


def test_daily_report(api, login, time):
    admin = login("admin")
    codes = [register(api, n).json()["token"]["access_code"] for n in range(4)]
    register(api, 0, department_id=2)  # same person, second department

    time.advance(minutes=10)
    first = call_next(api, admin).json()
    act(api, admin, first["id"], "start")
    time.advance(minutes=6)
    act(api, admin, first["id"], "complete")
    second = call_next(api, admin).json()
    act(api, admin, second["id"], "no-show")
    api.post(f"/api/tokens/{codes[2]}/cancel")

    report = api.get("/api/reports/daily", headers=admin).json()
    assert report["unique_patients"] == 4
    assert report["totals"] == {
        "registered": 5,
        "completed": 1,
        "no_show": 1,
        "cancelled": 1,
        "unfinished": 2,
        "average_wait_minutes": 13.0,  # 10 and 16
        "average_service_minutes": 6.0,
    }
    assert [d["registered"] for d in report["departments"]] == [1, 4]
    assert report["by_hour"] == [{"hour": 12, "registered": 5}]
    assert report["last_7_days"][-1] == {"date": "2026-03-10", "registered": 5}

    csv = api.get("/api/reports/daily.csv?date=2026-03-10", headers=admin)
    assert csv.headers["content-type"].startswith("text/csv")
    assert csv.text.splitlines()[-1] == "2026-03-10,All departments,5,1,1,1,2,13.0,6.0"

    empty = api.get("/api/reports/daily?date=2026-03-01", headers=admin).json()
    assert empty["totals"]["registered"] == 0 and empty["by_hour"] == []


# --- errors and deployment


def test_unknown_address_uses_the_error_format(api):
    response = api.post("/api/nope")
    assert response.status_code in (404, 405)
    assert set(response.json()["error"]) == {"code", "message"}


def test_without_a_built_client(db_url, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "settings", replace(main.settings, client_dist=tmp_path))
    with TestClient(main.create_app(db_url)) as client:
        assert client.get("/").status_code == 200
        missing = client.get("/nope")
        assert (missing.status_code, missing.json()["error"]["code"]) == (404, "not_found")


def test_a_crash_is_reported_as_json(db_url, monkeypatch):
    def broken(_db):
        raise RuntimeError("boom")

    monkeypatch.setattr(queue_service, "all_public_queues", broken)
    with TestClient(main.create_app(db_url), raise_server_exceptions=False) as client:
        response = client.get("/api/queues")
    assert (response.status_code, response.json()["error"]["code"]) == (500, "server_error")
    assert "boom" not in response.text


def test_vercel_needs_a_database_url(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("DATABASE_URL", "")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        _database_url()


def test_only_the_configured_site_may_call_the_server(db_url, monkeypatch):
    site = "https://site.example"
    monkeypatch.setattr(main, "settings", replace(main.settings, client_origins=(site,)))
    with TestClient(main.create_app(db_url)) as client:
        for origin, allowed in ((site, site), ("https://other.example", None)):
            response = client.get("/api/health", headers={"Origin": origin})
            assert response.headers.get("access-control-allow-origin") == allowed
