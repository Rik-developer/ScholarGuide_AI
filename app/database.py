"""SQLite helpers for ScholarGuide AI.

One place for connections, schema creation and lightweight migrations.
WAL is enabled once at init; every connection reuses it.
"""
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.environ.get(
    "SCHOLARGUIDE_DB",
    os.path.join(os.path.dirname(__file__), "..", "scholarguide.db"),
)


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


@contextmanager
def db():
    """Context manager yielding a connection, committing on success."""
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _columns(conn, table):
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("PRAGMA journal_mode=WAL")

    c.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        academic_level TEXT,
        percentage REAL,
        annual_income INTEGER,
        category TEXT,
        domicile_state TEXT,
        gender TEXT,
        course_stream TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS schemes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        provider TEXT,
        level TEXT,
        min_percentage REAL DEFAULT 0,
        max_income INTEGER DEFAULT 999999999,
        eligible_states TEXT,
        eligible_categories TEXT,
        eligible_genders TEXT,
        course_streams TEXT,
        deadline TEXT,
        description TEXT,
        source_url TEXT,
        is_active INTEGER DEFAULT 1
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        scheme_id INTEGER,
        status TEXT DEFAULT 'shortlisted',
        documents_submitted TEXT DEFAULT '[]',
        applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(id),
        FOREIGN KEY (scheme_id) REFERENCES schemes(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin_id TEXT,
        action TEXT,
        table_name TEXT,
        record_id INTEGER,
        old_values TEXT,
        new_values TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # --- lightweight migrations -------------------------------------------
    if "notes" not in _columns(conn, "applications"):
        c.execute("ALTER TABLE applications ADD COLUMN notes TEXT DEFAULT ''")
    if "updated_at" not in _columns(conn, "students"):
        c.execute("ALTER TABLE students ADD COLUMN updated_at TEXT")
        c.execute("UPDATE students SET updated_at = created_at WHERE updated_at IS NULL")

    # --- indexes ----------------------------------------------------------
    c.execute("CREATE INDEX IF NOT EXISTS idx_schemes_active ON schemes(is_active)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_schemes_provider ON schemes(provider)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_schemes_deadline ON schemes(deadline)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_applications_student ON applications(student_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_applications_scheme ON applications(scheme_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_students_email ON students(email)")

    conn.commit()
    conn.close()
    print("Database initialized at", DB_PATH)


if __name__ == "__main__":
    init_db()
