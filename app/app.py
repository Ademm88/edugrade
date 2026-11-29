"""EduGrade - portail de notes (projet pédagogique DevSecOps).

Failles initiales et état actuel (détails : docs/VULN_REGISTER.md) :
  V1  A03 Injection SQL             -> /api/search        CORRIGÉ (requête paramétrée)
  V2  A01 IDOR / contrôle d'accès   -> /api/grades/<id>   CORRIGÉ (contrôle de propriété)
  V3  A02/A05 secret codé en dur    -> SECRET_KEY         CORRIGÉ (variable d'environnement obligatoire)
  V4  A06 dépendances vulnérables   -> requirements.txt   CORRIGÉ (versions à jour)
  V5  A05 divulgation d'erreurs SQL -> /api/search        CORRIGÉ (erreur générique + journal JSON)
Tous les secrets et données sont FICTIFS.
"""
import os
import json
import logging
import sys
from datetime import datetime, timezone

import psycopg2
import psycopg2.extras
from flask import Flask, request, session, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

from security_utils import looks_like_sqli

app = Flask(__name__, static_folder="static")

# V3 corrigé : aucune valeur de repli, le démarrage échoue si SECRET_KEY est absente
app.secret_key = os.environ["SECRET_KEY"]


# ---------------------------------------------------------------- journaux JSON
class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "event": getattr(record, "event", record.getMessage()),
        }
        payload.update(getattr(record, "extra_fields", {}))
        return json.dumps(payload)


_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(JsonFormatter())
log = logging.getLogger("edugrade")
log.setLevel(logging.INFO)
log.addHandler(_handler)
log.propagate = False


def audit(event, level=logging.INFO, **fields):
    """Journal exploitable. Ne jamais passer de mot de passe ou de jeton ici."""
    fields.setdefault("ip", request.remote_addr if request else None)
    log.log(level, event, extra={"event": event, "extra_fields": fields})


# ---------------------------------------------------------------- base de données
def get_db():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        dbname=os.environ.get("DB_NAME", "edugrade"),
        user=os.environ.get("DB_USER", "edugrade"),
        password=os.environ["DB_PASSWORD"],  # fourni par l'environnement, jamais en dur
    )


def init_db():
    seed_pw = os.environ.get("SEED_PASSWORD", "Passw0rd!demo")  # valeur fictive de démo
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS users(
                 id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                 password_hash TEXT NOT NULL, role TEXT NOT NULL, full_name TEXT NOT NULL)"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS grades(
                 id SERIAL PRIMARY KEY, student_id INT REFERENCES users(id),
                 course TEXT NOT NULL, grade NUMERIC(4,2) NOT NULL, comment TEXT)"""
        )
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            users = [
                ("prof.martin", "teacher", "Martin Dupont"),
                ("alice", "student", "Alice Ben Salah"),
                ("bob", "student", "Bob Trabelsi"),
                ("chloe", "student", "Chloé Mansour"),
            ]
            for u, r, n in users:
                cur.execute(
                    "INSERT INTO users(username,password_hash,role,full_name) VALUES(%s,%s,%s,%s)",
                    (u, generate_password_hash(seed_pw), r, n),
                )
            cur.execute("SELECT id FROM users WHERE role='student' ORDER BY id")
            ids = [r[0] for r in cur.fetchall()]
            data = [("Maths", 14.5), ("Réseaux", 16), ("Sécurité", 12.75)]
            for sid in ids:
                for course, g in data:
                    cur.execute(
                        "INSERT INTO grades(student_id,course,grade,comment) VALUES(%s,%s,%s,%s)",
                        (sid, course, g, "Note fictive de démonstration"),
                    )


# ---------------------------------------------------------------- utilitaires
def current_user():
    return session.get("user")


def require_login():
    if not current_user():
        audit("auth_required", logging.WARNING, path=request.path)
        return jsonify(error="authentification requise"), 401
    return None


@app.after_request
def security_headers(resp):
    """En-têtes de sécurité (alertes passives ZAP 10020, 10021, 10038 corrigées)."""
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
    )
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers.pop("Server", None)
    return resp


# ---------------------------------------------------------------- routes
@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username, password = data.get("username", ""), data.get("password", "")
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, password_hash, role FROM users WHERE username=%s", (username,))
        row = cur.fetchone()
    if row and check_password_hash(row[1], password):
        session["user"] = {"id": row[0], "username": username, "role": row[2]}
        audit("login_success", user=username, role=row[2])
        return jsonify(message="connecté", role=row[2])
    audit("login_failed", logging.WARNING, user=username)  # le mot de passe n'est jamais journalisé
    return jsonify(error="identifiants invalides"), 401


@app.post("/logout")
def logout():
    session.clear()
    return jsonify(message="déconnecté")


@app.get("/api/me")
def me():
    """Session courante (pour l'interface) : identifiant et rôle uniquement."""
    user = current_user()
    if not user:
        return jsonify(error="authentification requise"), 401
    return jsonify(username=user["username"], role=user["role"])


@app.get("/api/grades")
def list_grades():
    """Toutes les notes avec le nom de l'étudiant : réservé aux enseignants."""
    denied = require_login()
    if denied:
        return denied
    if current_user()["role"] != "teacher":
        audit("access_denied", logging.WARNING, user=current_user()["username"], path=request.path)
        return jsonify(error="réservé aux enseignants"), 403
    with get_db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            "SELECT g.id, g.student_id, u.username, u.full_name, g.course, g.grade, g.comment "
            "FROM grades g JOIN users u ON u.id = g.student_id ORDER BY u.username, g.course"
        )
        return jsonify(cur.fetchall())


@app.get("/api/my-grades")
def my_grades():
    denied = require_login()
    if denied:
        return denied
    with get_db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            "SELECT id, course, grade, comment FROM grades WHERE student_id=%s",
            (current_user()["id"],),
        )
        return jsonify(cur.fetchall())


@app.get("/api/grades/<int:grade_id>")
def get_grade(grade_id):
    """V2 corrigé : un étudiant ne lit que ses propres notes ; l'enseignant lit tout.

    Une note d'autrui renvoie 404 (et non 403) pour ne pas révéler son existence.
    """
    denied = require_login()
    if denied:
        return denied
    with get_db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT id, student_id, course, grade, comment FROM grades WHERE id=%s", (grade_id,))
        row = cur.fetchone()
    user = current_user()
    if row and user["role"] != "teacher" and row["student_id"] != user["id"]:
        audit("access_denied", logging.WARNING, user=user["username"], path=request.path, grade_id=grade_id)
        row = None
    return (jsonify(row), 200) if row else (jsonify(error="introuvable"), 404)



@app.get("/api/search")
def search():
    """Recherche sécurisée des cours de l'étudiant connecté."""
    denied = require_login()
    if denied:
        return denied

    q = request.args.get("q", "").strip()

    # Validation d'entrée : longueur bornée, pas d'octet NUL (refusé par PostgreSQL -> erreur 500 vue par ZAP)
    if len(q) > 100 or "\x00" in q:
        audit("invalid_input", logging.WARNING, user=current_user()["username"], path=request.path)
        return jsonify(error="requête invalide"), 400

    if looks_like_sqli(q):
        audit(
            "sqli_suspected",
            logging.WARNING,
            user=current_user()["username"],
            path=request.path,
        )

    uid = current_user()["id"]

    try:
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT course, grade
                FROM grades
                WHERE student_id = %s
                  AND course LIKE %s
                """,
                (uid, f"%{q}%"),
            )
            return jsonify([
                {"course": r[0], "grade": str(r[1])}
                for r in cur.fetchall()
            ])

    except Exception as exc:
        # V5 : ni message d'erreur ni requête SQL renvoyés au client ou journalisés
        audit(
            "search_error",
            logging.ERROR,
            user=current_user()["username"],
            path=request.path,
            error_type=type(exc).__name__,
        )
        return jsonify(error="Une erreur interne est survenue"), 500



@app.post("/api/grades")
def add_grade():
    denied = require_login()
    if denied:
        return denied
    if current_user()["role"] != "teacher":
        audit("access_denied", logging.WARNING, user=current_user()["username"], path=request.path)
        return jsonify(error="réservé aux enseignants"), 403
    d = request.get_json(silent=True) or {}
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO grades(student_id,course,grade,comment) VALUES(%s,%s,%s,%s) RETURNING id",
            (d.get("student_id"), d.get("course"), d.get("grade"), d.get("comment", "")),
        )
        new_id = cur.fetchone()[0]
    audit("grade_created", user=current_user()["username"], grade_id=new_id)
    return jsonify(id=new_id), 201


try:
    init_db()
except Exception as exc:  # la base peut ne pas être prête au démarrage
    log.warning("init_db_deferred", extra={"event": "init_db_deferred", "extra_fields": {"reason": type(exc).__name__}})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
