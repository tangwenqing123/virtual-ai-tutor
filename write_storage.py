content = '''"""
Storage - Session Persistence with SQLite

Uses SQLite 5-table design for session management.
Pure Python, uses only standard library.
"""
import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Any


# Database path
DB_DIR = Path(__file__).parent / "sessions_db"
DB_PATH = DB_DIR / "tutor.db"

# JSON fields in sessions table that need serialization
SESSION_JSON_FIELDS = {"concepts", "mastery", "teaching_cache"}


def _ensure_dir():
    """Ensure storage directory exists."""
    DB_DIR.mkdir(exist_ok=True)


def _get_connection() -> sqlite3.Connection:
    """Get a database connection."""
    _ensure_dir()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _init_tables() -> None:
    """Initialize database tables if they don't exist."""
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        -- 1. Users table
        CREATE TABLE IF NOT EXISTS users (
            user_id     TEXT PRIMARY KEY,
            name        TEXT DEFAULT '',
            created_at  TEXT NOT NULL,
            updated_at  TEXT NOT NULL
        );

        -- 2. Sessions table
        CREATE TABLE IF NOT EXISTS sessions (
            session_id      TEXT PRIMARY KEY,
            user_id         TEXT DEFAULT 'anonymous',
            topic           TEXT DEFAULT '',
            level           TEXT DEFAULT 'beginner',
            syllabus        TEXT DEFAULT '',
            current_index   INTEGER DEFAULT 0,
            total_concepts  INTEGER DEFAULT 0,
            status          TEXT DEFAULT 'in_progress',
            concepts        TEXT DEFAULT '[]',
            mastery         TEXT DEFAULT '{}',
            teaching_cache  TEXT DEFAULT '{}',
            created_at      TEXT NOT NULL,
            updated_at      TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        -- 3. Concepts table
        CREATE TABLE IF NOT EXISTS concepts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT NOT NULL,
            concept_id      TEXT NOT NULL,
            name            TEXT DEFAULT '',
            description     TEXT DEFAULT '',
            dependency_ids  TEXT DEFAULT '[]',
            mastery_history TEXT DEFAULT '[]',
            teaching_cache  TEXT DEFAULT '{}',
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        -- 4. Answers table
        CREATE TABLE IF NOT EXISTS answers (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT NOT NULL,
            user_id         TEXT DEFAULT 'anonymous',
            concept_id      TEXT NOT NULL,
            question        TEXT DEFAULT '',
            correct_answer  TEXT DEFAULT '',
            user_answer     TEXT DEFAULT '',
            is_correct      INTEGER DEFAULT 0,
            mastery_before  REAL DEFAULT 0.0,
            mastery_after   REAL DEFAULT 0.0,
            answered_at     TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        -- 5. Profiles table
        CREATE TABLE IF NOT EXISTS profiles (
            user_id             TEXT PRIMARY KEY,
            total_concepts      INTEGER DEFAULT 0,
            overall_mastery_avg REAL DEFAULT 0.0,
            concept_stats       TEXT DEFAULT '{}',
            strong_topics       TEXT DEFAULT '[]',
            weak_topics         TEXT DEFAULT '[]',
            learning_speed      REAL DEFAULT 1.0,
            suggested_P_init    REAL DEFAULT 0.3,
            suggested_P_learn   REAL DEFAULT 0.2,
            preferred_level     TEXT DEFAULT 'beginner',
            updated_at          TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        -- Indexes
        CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
        CREATE INDEX IF NOT EXISTS idx_concepts_session_id ON concepts(session_id);
        CREATE INDEX IF NOT EXISTS idx_concepts_concept_id ON concepts(concept_id);
        CREATE INDEX IF NOT EXISTS idx_answers_session_id ON answers(session_id);
        CREATE INDEX IF NOT EXISTS idx_answers_user_id ON answers(user_id);
        CREATE INDEX IF NOT EXISTS idx_answers_concept_id ON answers(concept_id);
    """)

    conn.commit()
    conn.close()


def _migrate_from_json() -> None:
    """Migrate old JSON files to SQLite if DB doesn't exist yet."""
    if DB_PATH.exists():
        return

    _ensure_dir()
    json_files = list(DB_DIR.glob("*.json"))
    if not json_files:
        return

    _init_tables()
    conn = _get_connection()
    cursor = conn.cursor()

    for file_path in json_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            session_id = data.get("session_id")
            if not session_id:
                continue

            concepts = json.dumps(data.get("concepts", []))
            mastery = json.dumps(data.get("mastery", {}))
            teaching_cache = json.dumps(data.get("teaching_cache", {}))

            now = datetime.now().isoformat()
            created_at = data.get("created_at", now)
            updated_at = data.get("updated_at", now)

            cursor.execute("""
                INSERT OR IGNORE INTO sessions (
                    session_id, user_id, topic, level, syllabus,
                    current_index, total_concepts, status,
                    concepts, mastery, teaching_cache,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                data.get("user_id", "anonymous"),
                data.get("topic", ""),
                data.get("level", "beginner"),
                data.get("syllabus", ""),
                data.get("current_index", 0),
                data.get("total_concepts", 0),
                data.get("status", "in_progress"),
                concepts,
                mastery,
                teaching_cache,
                created_at,
                updated_at,
            ))
        except (json.JSONDecodeError, IOError, Exception):
            continue

    conn.commit()
    conn.close()


_init_tables()
_migrate_from_json()


# ==================== Old API (Backward Compatibility) ====================


def save_session(session_data: dict) -> None:
    """
    Save session data with merge strategy.

    Args:
        session_data: Session data dict, must contain 'session_id'
    """
    session_id = session_data.get("session_id")
    if not session_id:
        raise ValueError("session_data must contain 'session_id'")

    existing = load_session(session_id) or {}
    merged = {**existing, **session_data}

    merged["updated_at"] = datetime.now().isoformat()
    if "created_at" not in merged:
        merged["created_at"] = merged["updated_at"]

    for field in SESSION_JSON_FIELDS:
        if field in merged:
            merged[field] = json.dumps(merged[field])

    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO sessions (
            session_id, user_id, topic, level, syllabus,
            current_index, total_concepts, status,
            concepts, mastery, teaching_cache,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        merged.get("session_id"),
        merged.get("user_id", "anonymous"),
        merged.get("topic", ""),
        merged.get("level", "beginner"),
        merged.get("syllabus", ""),
        merged.get("current_index", 0),
        merged.get("total_concepts", 0),
        merged.get("status", "in_progress"),
        merged.get("concepts", "[]"),
        merged.get("mastery", "{}"),
        merged.get("teaching_cache", "{}"),
        merged.get("created_at"),
        merged.get("updated_at"),
    ))

    conn.commit()
    conn.close()


def load_session(session_id: str) -> dict | None:
    """
    Load session data.

    Args:
        session_id: The session ID to load

    Returns:
        Session data dict, or None if not found
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
    row = cursor.fetchone()

    conn.close()

    if row is None:
        return None

    result = dict(row)

    for field in SESSION_JSON_FIELDS:
        if field in result:
            try:
                result[field] = json.loads(result[field])
            except (json.JSONDecodeError, TypeError):
                result[field] = {} if field == "mastery" or field == "teaching_cache" else []

    return result


def list_sessions() -> list[dict]:
    """
    List all saved sessions (summary only).

    Returns:
        List of session summaries, sorted by updated_at descending
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT session_id, topic, level, current_index, total_concepts,
               status, created_at, updated_at
        FROM sessions ORDER BY updated_at DESC
    """)

    sessions = []
    for row in cursor.fetchall():
        sessions.append({
            "id": row["session_id"],
            "topic": row["topic"],
            "level": row["level"],
            "current_index": row["current_index"],
            "total_concepts": row["total_concepts"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })

    conn.close()
    return sessions


def delete_session(session_id: str) -> None:
    """
    Delete a session and related data.

    Args:
        session_id: The session ID to delete
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM answers WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM concepts WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))

    conn.commit()
    conn.close()


# ==================== New API - Users ====================


def create_user(user_id: str, name: str = "") -> dict:
    """
    Create a new user.

    Args:
        user_id: Unique user ID
        name: User display name

    Returns:
        Created user data
    """
    now = datetime.now().isoformat()

    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO users (user_id, name, created_at, updated_at)
        VALUES (?, ?, ?, ?)
    """, (user_id, name, now, now))

    conn.commit()
    conn.close()

    return {"user_id": user_id, "name": name, "created_at": now, "updated_at": now}


def get_user(user_id: str) -> dict | None:
    """
    Get user by ID.

    Args:
        user_id: User ID to search

    Returns:
        User dict or None
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()

    conn.close()

    return dict(row) if row else None


# ==================== New API - Concepts ====================


def save_concept(session_id: str, concept: dict) -> None:
    """
    Save a concept for a session.

    Args:
        session_id: Session ID
        concept: Concept dict with concept_id, name, description, etc.
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO concepts (
            session_id, concept_id, name, description,
            dependency_ids, mastery_history, teaching_cache
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        session_id,
        concept.get("concept_id", ""),
        concept.get("name", ""),
        concept.get("description", ""),
        json.dumps(concept.get("dependency_ids", [])),
        json.dumps(concept.get("mastery_history", [])),
        json.dumps(concept.get("teaching_cache", {})),
    ))

    conn.commit()
    conn.close()


def get_session_concepts(session_id: str) -> list[dict]:
    """
    Get all concepts for a session.

    Args:
        session_id: Session ID

    Returns:
        List of concept dicts
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM concepts WHERE session_id = ?", (session_id,))

    concepts = []
    for row in cursor.fetchall():
        concept = dict(row)
        for field in ["dependency_ids", "mastery_history", "teaching_cache"]:
            try:
                concept[field] = json.loads(concept[field])
            except (json.JSONDecodeError, TypeError):
                concept[field] = {} if field == "teaching_cache" else []
        concepts.append(concept)

    conn.close()
    return concepts


def update_concept_mastery(session_id: str, concept_id: str, mastery: float) -> None:
    """
    Update mastery for a concept.

    Args:
        session_id: Session ID
        concept_id: Concept ID
        mastery: New mastery value (0.0-1.0)
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT mastery_history FROM concepts WHERE session_id = ? AND concept_id = ?",
                   (session_id, concept_id))
    row = cursor.fetchone()

    if row:
        try:
            history = json.loads(row["mastery_history"])
        except (json.JSONDecodeError, TypeError):
            history = []
    else:
        history = []

    history.append({
        "timestamp": datetime.now().isoformat(),
        "mastery": mastery,
        "action": "update",
    })

    cursor.execute("""
        UPDATE concepts SET mastery_history = ?
        WHERE session_id = ? AND concept_id = ?
    """, (json.dumps(history), session_id, concept_id))

    conn.commit()
    conn.close()


def append_mastery_history(session_id: str, concept_id: str, entry: dict) -> None:
    """
    Append an entry to concept's mastery history.

    Args:
        session_id: Session ID
        concept_id: Concept ID
        entry: Entry dict with timestamp, mastery, action
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT mastery_history FROM concepts WHERE session_id = ? AND concept_id = ?",
                   (session_id, concept_id))
    row = cursor.fetchone()

    if row:
        try:
            history = json.loads(row["mastery_history"])
        except (json.JSONDecodeError, TypeError):
            history = []
    else:
        history = []

    history.append(entry)

    cursor.execute("""
        UPDATE concepts SET mastery_history = ?
        WHERE session_id = ? AND concept_id = ?
    """, (json.dumps(history), session_id, concept_id))

    conn.commit()
    conn.close()


# ==================== New API - Answers ====================


def record_answer(answer_data: dict) -> None:
    """
    Record an answer.

    Args:
        answer_data: Answer dict with session_id, concept_id, question, answers, etc.
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO answers (
            session_id, user_id, concept_id, question,
            correct_answer, user_answer, is_correct,
            mastery_before, mastery_after, answered_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        answer_data.get("session_id", ""),
        answer_data.get("user_id", "anonymous"),
        answer_data.get("concept_id", ""),
        answer_data.get("question", ""),
        answer_data.get("correct_answer", ""),
        answer_data.get("user_answer", ""),
        1 if answer_data.get("is_correct", False) else 0,
        answer_data.get("mastery_before", 0.0),
        answer_data.get("mastery_after", 0.0),
        answer_data.get("answered_at", datetime.now().isoformat()),
    ))

    conn.commit()
    conn.close()


def get_session_answers(session_id: str) -> list[dict]:
    """
    Get all answers for a session.

    Args:
        session_id: Session ID

    Returns:
        List of answer dicts
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM answers WHERE session_id = ? ORDER BY answered_at DESC",
                   (session_id,))

    answers = []
    for row in cursor.fetchall():
        answer = dict(row)
        answer["is_correct"] = bool(answer["is_correct"])
        answers.append(answer)

    conn.close()
    return answers


def get_user_answers(user_id: str, limit: int = 50) -> list[dict]:
    """
    Get recent answers for a user.

    Args:
        user_id: User ID
        limit: Maximum number of answers to return

    Returns:
        List of answer dicts
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM answers WHERE user_id = ?
        ORDER BY answered_at DESC LIMIT ?
    """, (user_id, limit))

    answers = []
    for row in cursor.fetchall():
        answer = dict(row)
        answer["is_correct"] = bool(answer["is_correct"])
        answers.append(answer)

    conn.close()
    return answers


# ==================== New API - Profiles ====================


def get_profile(user_id: str) -> dict | None:
    """
    Get user profile.

    Args:
        user_id: User ID

    Returns:
        Profile dict or None
    """
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()

    conn.close()

    if row is None:
        return None

    profile = dict(row)
    for field in ["concept_stats", "strong_topics", "weak_topics"]:
        try:
            profile[field] = json.loads(profile[field])
        except (json.JSONDecodeError, TypeError):
            profile[field] = {} if field == "concept_stats" else []

    return profile


def update_profile(user_id: str, profile_data: dict) -> None:
    """
    Update user profile.

    Args:
        user_id: User ID
        profile_data: Profile data to update
    """
    conn = _get_connection()
    cursor = conn.cursor()

    existing = get_profile(user_id)
    if existing:
        merged = {**existing, **profile_data}
    else:
        merged = profile_data.copy()

    merged["user_id"] = user_id
    merged["updated_at"] = datetime.now().isoformat()

    for field in ["concept_stats", "strong_topics", "weak_topics"]:
        if field in merged:
            merged[field] = json.dumps(merged[field])

    cursor.execute("""
        INSERT OR REPLACE INTO profiles (
            user_id, total_concepts, overall_mastery_avg,
            concept_stats, strong_topics, weak_topics,
            learning_speed, suggested_P_init, suggested_P_learn,
            preferred_level, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        merged.get("user_id"),
        merged.get("total_concepts", 0),
        merged.get("overall_mastery_avg", 0.0),
        merged.get("concept_stats", "{}"),
        merged.get("strong_topics", "[]"),
        merged.get("weak_topics", "[]"),
        merged.get("learning_speed", 1.0),
        merged.get("suggested_P_init", 0.3),
        merged.get("suggested_P_learn", 0.2),
        merged.get("preferred_level", "beginner"),
        merged.get("updated_at"),
    ))

    conn.commit()
    conn.close()
'''

with open('storage.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('storage.py written successfully')