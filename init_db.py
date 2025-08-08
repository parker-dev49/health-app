import sqlite3

conn = sqlite3.connect("health_tracker.db")
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symptom TEXT NOT NULL,
    date TEXT NOT NULL
)
''')

conn.commit()
conn.close()

print("Database initialized!")
