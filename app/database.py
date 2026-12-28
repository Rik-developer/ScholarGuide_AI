import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "scholarguide.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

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
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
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

    conn.commit()
    conn.close()
    print("Database initialized at", DB_PATH)

if __name__ == "__main__":
    init_db()
