import sqlite3

conn = sqlite3.connect("giveaways.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS giveaways (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id TEXT,
    message_id INTEGER,
    winners_count INTEGER,
    end_time INTEGER,
    finished INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS participants (
    giveaway_id INTEGER,
    user_id INTEGER
)
""")

conn.commit()