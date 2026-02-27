import sqlite3
import os

def create_db():
    if not os.path.exists("data"):
        os.makedirs("data")

    conn = sqlite3.connect("data/users.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password BLOB,
            resume TEXT,
            job_description TEXT
        )
    """)

    conn.commit()
    conn.close()
