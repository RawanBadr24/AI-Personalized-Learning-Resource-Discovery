import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import hmac
import secrets

class MemoryStore:
    """SQLite persistence for learner accounts, profiles, history and roadmap progress."""
    def __init__(self, path="data/memory.sqlite3"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.db() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS profiles(
                user_id TEXT PRIMARY KEY, profile TEXT, summary TEXT, updated TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS turns(
                id INTEGER PRIMARY KEY, user_id TEXT, user_text TEXT,
                assistant_summary TEXT, created TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS users(
                username TEXT PRIMARY KEY, password_hash TEXT NOT NULL,
                salt TEXT NOT NULL, created TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS roadmaps(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL,
                run_id TEXT UNIQUE NOT NULL, goal TEXT NOT NULL,
                roadmap_json TEXT NOT NULL, created TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS stage_progress(
                user_id TEXT NOT NULL, run_id TEXT NOT NULL, stage_index INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0, updated TEXT NOT NULL,
                PRIMARY KEY(user_id, run_id, stage_index))""")

    def db(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        return c

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000).hex()

    def register(self, username, password):
        username = username.strip().lower()
        if len(username) < 3:
            return False, "Username must contain at least 3 characters."
        if len(password) < 8:
            return False, "Password must contain at least 8 characters."
        salt = secrets.token_bytes(16)
        try:
            with self.db() as c:
                c.execute("INSERT INTO users(username,password_hash,salt,created) VALUES(?,?,?,?)",
                          (username, self._hash_password(password, salt), salt.hex(),
                           datetime.now(timezone.utc).isoformat()))
            return True, "Account created. You can now sign in."
        except sqlite3.IntegrityError:
            return False, "That username is already registered."

    def authenticate(self, username, password):
        username = username.strip().lower()
        with self.db() as c:
            row = c.execute("SELECT password_hash,salt FROM users WHERE username=?", (username,)).fetchone()
        if not row:
            return False
        candidate = self._hash_password(password, bytes.fromhex(row["salt"]))
        return hmac.compare_digest(candidate, row["password_hash"])

    def get(self, user):
        with self.db() as c:
            row = c.execute("SELECT profile,summary FROM profiles WHERE user_id=?", (user,)).fetchone()
        if not row:
            return {}, ""
        try:
            return json.loads(row["profile"] or "{}"), row["summary"] or ""
        except Exception:
            return {}, row["summary"] or ""

    def save(self, user, profile, summary=None):
        _, old = self.get(user)
        summary = old if summary is None else summary
        with self.db() as c:
            c.execute("""INSERT INTO profiles VALUES(?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET profile=excluded.profile,
                summary=excluded.summary,updated=excluded.updated""",
                (user, json.dumps(profile, ensure_ascii=False), summary,
                 datetime.now(timezone.utc).isoformat()))

    def turn(self, user, request, answer):
        with self.db() as c:
            c.execute("INSERT INTO turns(user_id,user_text,assistant_summary,created) VALUES(?,?,?,?)",
                      (user, request, answer, datetime.now(timezone.utc).isoformat()))

    def update_summary(self, user, summary):
        profile, _ = self.get(user)
        self.save(user, profile, summary)

    def save_roadmap(self, user, roadmap):
        with self.db() as c:
            c.execute("""INSERT OR REPLACE INTO roadmaps(user_id,run_id,goal,roadmap_json,created)
                VALUES(?,?,?,?,?)""",
                (user, roadmap["run_id"], roadmap["learner"].get("objective", ""),
                 json.dumps(roadmap, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
            for i, _ in enumerate(roadmap.get("stages", [])):
                c.execute("""INSERT OR IGNORE INTO stage_progress
                    (user_id,run_id,stage_index,completed,updated) VALUES(?,?,?,?,?)""",
                    (user, roadmap["run_id"], i, 0, datetime.now(timezone.utc).isoformat()))

    def history(self, user, limit=30):
        with self.db() as c:
            rows = c.execute("""SELECT run_id,goal,created,roadmap_json FROM roadmaps
                WHERE user_id=? ORDER BY created DESC LIMIT ?""", (user, limit)).fetchall()
        out = []
        for row in rows:
            try:
                data = json.loads(row["roadmap_json"])
                out.append({"run_id": row["run_id"], "goal": row["goal"],
                            "created": row["created"], "roadmap": data})
            except Exception:
                continue
        return out

    def get_roadmap(self, user, run_id):
        with self.db() as c:
            row = c.execute("SELECT roadmap_json FROM roadmaps WHERE user_id=? AND run_id=?",
                            (user, run_id)).fetchone()
        return json.loads(row["roadmap_json"]) if row else None

    def set_stage_completed(self, user, run_id, stage_index, completed):
        with self.db() as c:
            c.execute("""INSERT INTO stage_progress(user_id,run_id,stage_index,completed,updated)
                VALUES(?,?,?,?,?) ON CONFLICT(user_id,run_id,stage_index) DO UPDATE SET
                completed=excluded.completed,updated=excluded.updated""",
                (user, run_id, int(stage_index), int(bool(completed)),
                 datetime.now(timezone.utc).isoformat()))

    def progress(self, user, run_id):
        with self.db() as c:
            rows = c.execute("""SELECT stage_index,completed FROM stage_progress
                WHERE user_id=? AND run_id=? ORDER BY stage_index""", (user, run_id)).fetchall()
        return {int(r["stage_index"]): bool(r["completed"]) for r in rows}
