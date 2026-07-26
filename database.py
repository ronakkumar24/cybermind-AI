import sqlite3

DB_PATH = "cybermind.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        priority TEXT DEFAULT '🟡 Medium',
        completed INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        tag TEXT DEFAULT '📌 General',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def add_task(title, priority="🟡 Medium"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO tasks (title, priority) VALUES (?, ?)", (title, priority))
    conn.commit(); conn.close()

def get_tasks():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, title, priority, completed, created_at FROM tasks ORDER BY completed ASC, id DESC").fetchall()
    conn.close(); return rows

def complete_task(tid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE tasks SET completed=1 WHERE id=?", (tid,))
    conn.commit(); conn.close()

def delete_task(tid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM tasks WHERE id=?", (tid,))
    conn.commit(); conn.close()

def add_note(title, content, tag="📌 General"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO notes (title, content, tag) VALUES (?, ?, ?)", (title, content, tag))
    conn.commit(); conn.close()

def get_notes():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, title, content, tag, created_at FROM notes ORDER BY id DESC").fetchall()
    conn.close(); return rows

def delete_note(nid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM notes WHERE id=?", (nid,))
    conn.commit(); conn.close()
