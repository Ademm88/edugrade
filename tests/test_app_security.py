"""Tests de non-régression des corrections V1, V2, V5 (sans base de données réelle)."""
import os
import sys

import pytest

os.environ.setdefault("SECRET_KEY", "test-only-secret-key")
os.environ.setdefault("DB_PASSWORD", "test-only")
os.environ.setdefault("DB_HOST", "127.0.0.1")  # aucune base : init_db() échoue proprement
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import app as edugrade  # noqa: E402

ALICE = {"id": 2, "username": "alice", "role": "student"}
BOB_GRADE = {"id": 4, "student_id": 3, "course": "Maths", "grade": "14.50", "comment": "x"}
ALICE_GRADE = {"id": 1, "student_id": 2, "course": "Maths", "grade": "14.50", "comment": "x"}
TEACHER = {"id": 1, "username": "prof.martin", "role": "teacher"}


class FakeCursor:
    def __init__(self, row=None, rows=None, error=None):
        self.row, self.rows, self.error = row, rows or [], error
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        if self.error:
            raise self.error

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeConn:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self, **_kwargs):
        return self._cursor

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def client():
    edugrade.app.config["TESTING"] = True
    return edugrade.app.test_client()


def use_cursor(monkeypatch, cursor):
    monkeypatch.setattr(edugrade, "get_db", lambda: FakeConn(cursor))
    return cursor


def login_as(client, user):
    with client.session_transaction() as sess:
        sess["user"] = user


# ------------------------------------------------------------------ authentification
def test_unauthenticated_access_is_rejected(client):
    assert client.get("/api/grades/1").status_code == 401
    assert client.get("/api/search?q=x").status_code == 401


# ------------------------------------------------------------------ V2 IDOR
def test_v2_student_cannot_read_other_student_grade(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(row=BOB_GRADE))
    login_as(client, ALICE)
    resp = client.get("/api/grades/4")
    assert resp.status_code == 404
    assert "student_id" not in resp.get_data(as_text=True)


def test_v2_student_can_read_own_grade(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(row=ALICE_GRADE))
    login_as(client, ALICE)
    assert client.get("/api/grades/1").status_code == 200


def test_v2_teacher_can_read_any_grade(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(row=BOB_GRADE))
    login_as(client, TEACHER)
    assert client.get("/api/grades/4").status_code == 200


# ------------------------------------------------------------------ V1 injection SQL
def test_v1_search_payload_is_bound_parameter(client, monkeypatch):
    cur = use_cursor(monkeypatch, FakeCursor(rows=[]))
    login_as(client, ALICE)
    payload = "zzz' UNION SELECT username, password_hash FROM users --"
    resp = client.get("/api/search", query_string={"q": payload})
    assert resp.status_code == 200
    sql, params = cur.calls[0]
    assert "UNION" not in sql and payload not in sql
    assert params == (ALICE["id"], f"%{payload}%")


# ------------------------------------------------------------------ V5 divulgation d'erreur
def test_v5_search_error_is_generic(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(error=Exception('syntax error at or near "FROM grades"')))
    login_as(client, ALICE)
    resp = client.get("/api/search", query_string={"q": "'"})
    body = resp.get_data(as_text=True)
    assert resp.status_code == 500
    assert "syntax" not in body and "grades" not in body and "SELECT" not in body


# ------------------------------------------------------------------ en-têtes de sécurité (ZAP)
def test_security_headers_present(client):
    resp = client.get("/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in resp.headers["Content-Security-Policy"]


# ------------------------------------------------------------------ liste enseignant (A01)
def test_student_cannot_list_all_grades(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(rows=[BOB_GRADE]))
    login_as(client, ALICE)
    assert client.get("/api/grades").status_code == 403


def test_teacher_can_list_all_grades(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(rows=[BOB_GRADE, ALICE_GRADE]))
    login_as(client, TEACHER)
    resp = client.get("/api/grades")
    assert resp.status_code == 200 and len(resp.get_json()) == 2


def test_me_requires_login(client):
    assert client.get("/api/me").status_code == 401


# ------------------------------------------------------------------ validation d'entrée (500 ZAP)
def test_search_rejects_nul_byte_and_long_input(client, monkeypatch):
    use_cursor(monkeypatch, FakeCursor(rows=[]))
    login_as(client, ALICE)
    assert client.get("/api/search", query_string={"q": "a\x00b"}).status_code == 400
    assert client.get("/api/search", query_string={"q": "x" * 101}).status_code == 400
