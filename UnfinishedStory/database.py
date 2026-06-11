# database.py
import sqlite3
import random
import string

DATABASE = 'unfinished.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                code TEXT PRIMARY KEY,
                giver_id TEXT,
                receiver_id TEXT,
                current_question_index INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                room_code TEXT,
                name TEXT,
                FOREIGN KEY (room_code) REFERENCES rooms(code)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code TEXT,
                user_id TEXT,
                question_index INTEGER,
                answer_text TEXT,
                is_prepopulated BOOLEAN DEFAULT 0,
                FOREIGN KEY (room_code) REFERENCES rooms(code)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS guesses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code TEXT,
                user_id TEXT,
                question_index INTEGER,
                guessed_text TEXT,
                FOREIGN KEY (room_code) REFERENCES rooms(code)
            )
        ''')

def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def create_room(giver_id):
    code = generate_code()
    with get_db() as conn:
        conn.execute('INSERT INTO rooms (code, giver_id) VALUES (?, ?)', (code, giver_id))
        # Insert user if they don't exist yet, then always update their current room code
        conn.execute('INSERT OR IGNORE INTO users (id, room_code, name) VALUES (?, ?, ?)',
                     (giver_id, code, 'Giver'))
        conn.execute('UPDATE users SET room_code = ? WHERE id = ?', (code, giver_id))
    return code

def join_room(code, user_id, name='Receiver'):
    with get_db() as conn:
        room = conn.execute('SELECT * FROM rooms WHERE code = ?', (code,)).fetchone()
        if not room:
            return False
        if room['receiver_id'] is not None and room['receiver_id'] != user_id:
            return False  # room full
        conn.execute('UPDATE rooms SET receiver_id = ? WHERE code = ?', (user_id, code))
        conn.execute('INSERT OR IGNORE INTO users (id, room_code, name) VALUES (?, ?, ?)', (user_id, code, name))
        return True