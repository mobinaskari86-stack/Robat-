import sqlite3
import json

DB_PATH = "dating.db"

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        name TEXT,
        age INTEGER,
        gender TEXT,
        orientation TEXT,
        city TEXT,
        city_hidden INTEGER DEFAULT 0,
        bio TEXT,
        profile_photo TEXT,
        gallery_private INTEGER DEFAULT 0,
        is_blocked_by_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS gallery_photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        file_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS blocks (
        blocker_id INTEGER,
        blocked_id INTEGER,
        PRIMARY KEY (blocker_id, blocked_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS chat_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_id INTEGER,
        to_id INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS gallery_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_id INTEGER,
        to_id INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        media_type TEXT,
        file_id TEXT,
        caption TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS bot_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )''')
    c.execute("INSERT OR IGNORE INTO bot_settings (key, value) VALUES ('bot_enabled', '1')")

    conn.commit()
    conn.close()

# ---------- USER ----------
def get_user(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "user_id": row[0], "username": row[1], "name": row[2], "age": row[3],
        "gender": row[4], "orientation": row[5], "city": row[6], "city_hidden": row[7],
        "bio": row[8], "profile_photo": row[9], "gallery_private": row[10],
        "is_blocked_by_admin": row[11]
    }

def create_or_update_user(user_id, **kwargs):
    existing = get_user(user_id)
    conn = get_conn()
    c = conn.cursor()
    if existing:
        for key, val in kwargs.items():
            c.execute(f"UPDATE users SET {key}=? WHERE user_id=?", (val, user_id))
    else:
        fields = ["user_id"] + list(kwargs.keys())
        values = [user_id] + list(kwargs.values())
        placeholders = ",".join(["?"] * len(fields))
        c.execute(f"INSERT INTO users ({','.join(fields)}) VALUES ({placeholders})", values)
    conn.commit()
    conn.close()

def get_all_users():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT user_id, name, city, gender FROM users")
    rows = c.fetchall()
    conn.close()
    return rows

def find_users_by_city(city, exclude_user_id, gender_filter=None, age_filter=None):
    conn = get_conn()
    c = conn.cursor()
    query = "SELECT user_id, name, age, gender, orientation, city, bio, profile_photo FROM users WHERE city=? AND user_id != ?"
    params = [city, exclude_user_id]
    if gender_filter:
        query += " AND gender=?"
        params.append(gender_filter)
    if age_filter:
        query += " AND age=?"
        params.append(age_filter)
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def find_random_user(exclude_user_id, exclude_ids=None):
    conn = get_conn()
    c = conn.cursor()
    exclude_ids = exclude_ids or []
    all_excluded = [exclude_user_id] + exclude_ids
    placeholders = ",".join(["?"] * len(all_excluded))
    c.execute(f"SELECT user_id, name, age, gender, orientation, city, bio, profile_photo FROM users WHERE user_id NOT IN ({placeholders}) ORDER BY RANDOM() LIMIT 1", all_excluded)
    row = c.fetchone()
    conn.close()
    return row

# ---------- GALLERY ----------
def add_gallery_photo(user_id, file_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO gallery_photos (user_id, file_id) VALUES (?,?)", (user_id, file_id))
    conn.commit()
    conn.close()

def get_gallery_photos(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, file_id FROM gallery_photos WHERE user_id=? ORDER BY created_at DESC", (user_id,))
    rows = c.fetchall()
    conn.close()
    return rows

# ---------- BLOCKS ----------
def block_user(blocker_id, blocked_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO blocks (blocker_id, blocked_id) VALUES (?,?)", (blocker_id, blocked_id))
    conn.commit()
    conn.close()

def is_blocked(user_a, user_b):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)",
              (user_a, user_b, user_b, user_a))
    result = c.fetchone()
    conn.close()
    return result is not None

def get_blocked_ids(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT blocked_id FROM blocks WHERE blocker_id=?", (user_id,))
    blocked = [r[0] for r in c.fetchall()]
    c.execute("SELECT blocker_id FROM blocks WHERE blocked_id=?", (user_id,))
    blocked += [r[0] for r in c.fetchall()]
    conn.close()
    return blocked

# ---------- CHAT REQUESTS ----------
def create_chat_request(from_id, to_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id FROM chat_requests WHERE from_id=? AND to_id=? AND status='pending'", (from_id, to_id))
    if c.fetchone():
        conn.close()
        return None
    c.execute("INSERT INTO chat_requests (from_id, to_id) VALUES (?,?)", (from_id, to_id))
    conn.commit()
    req_id = c.lastrowid
    conn.close()
    return req_id

def get_chat_request(req_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM chat_requests WHERE id=?", (req_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "from_id": row[1], "to_id": row[2], "status": row[3]}

def update_chat_request(req_id, status):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE chat_requests SET status=? WHERE id=?", (status, req_id))
    conn.commit()
    conn.close()

# ---------- GALLERY REQUESTS ----------
def create_gallery_request(from_id, to_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id FROM gallery_requests WHERE from_id=? AND to_id=? AND status='pending'", (from_id, to_id))
    if c.fetchone():
        conn.close()
        return None
    c.execute("INSERT INTO gallery_requests (from_id, to_id) VALUES (?,?)", (from_id, to_id))
    conn.commit()
    req_id = c.lastrowid
    conn.close()
    return req_id

def get_gallery_request(req_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM gallery_requests WHERE id=?", (req_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "from_id": row[1], "to_id": row[2], "status": row[3]}

def update_gallery_request(req_id, status):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE gallery_requests SET status=? WHERE id=?", (status, req_id))
    conn.commit()
    conn.close()

def has_gallery_access(from_id, to_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT 1 FROM gallery_requests WHERE from_id=? AND to_id=? AND status='accepted'", (from_id, to_id))
    result = c.fetchone()
    conn.close()
    return result is not None

# ---------- POSTS ----------
def create_post(user_id, media_type, file_id, caption):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO posts (user_id, media_type, file_id, caption) VALUES (?,?,?,?)",
              (user_id, media_type, file_id, caption))
    conn.commit()
    conn.close()

def get_posts_page(offset=0, limit=10):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''SELECT p.id, p.user_id, p.media_type, p.file_id, p.caption, p.created_at, u.name
                 FROM posts p JOIN users u ON p.user_id = u.user_id
                 ORDER BY p.created_at DESC LIMIT ? OFFSET ?''', (limit, offset))
    rows = c.fetchall()
    conn.close()
    return rows

# ---------- ADMIN ----------
def is_bot_enabled():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT value FROM bot_settings WHERE key='bot_enabled'")
    row = c.fetchone()
    conn.close()
    return row[0] == '1' if row else True

def set_bot_enabled(enabled: bool):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE bot_settings SET value=? WHERE key='bot_enabled'", ('1' if enabled else '0',))
    conn.commit()
    conn.close()

def admin_block_user(user_id, blocked: bool):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE users SET is_blocked_by_admin=? WHERE user_id=?", (1 if blocked else 0, user_id))
    conn.commit()
    conn.close()

init_db()
