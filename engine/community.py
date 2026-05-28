"""
诗境 — 社区引擎：用户系统 + 帖子 + 点赞
"""
import sqlite3
import hashlib
import uuid
import json
import time
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "engine" / "poetry.db"


def _db():
    db = sqlite3.connect(str(DB_PATH))
    db.row_factory = sqlite3.Row
    return db


def init_community():
    """创建社区相关表"""
    db = _db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            token TEXT UNIQUE,
            display_name TEXT DEFAULT '',
            avatar TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            bio TEXT DEFAULT '',
            created_at INTEGER DEFAULT (strftime('%s','now'))
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            images TEXT DEFAULT '[]',
            poem_ref TEXT DEFAULT '',
            like_count INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT (strftime('%s','now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS likes (
            user_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            PRIMARY KEY(user_id, post_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(post_id) REFERENCES posts(id)
        );
    """)
    # 兼容已有数据库：补加缺失的列
    for col, typ in [("display_name", "TEXT DEFAULT ''"), ("phone", "TEXT DEFAULT ''")]:
        try:
            db.execute(f"ALTER TABLE users ADD COLUMN {col} {typ}")
        except sqlite3.OperationalError:
            pass  # 列已存在
    db.commit()
    db.close()


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def register(username: str, password: str, phone: str = "",
             display_name: str = "") -> dict:
    if len(username) < 2 or len(username) > 20:
        return {"error": "用户名 2-20 个字符"}
    if len(password) < 4:
        return {"error": "密码至少 4 位"}
    if not phone or len(phone) != 11 or not phone.isdigit():
        return {"error": "请输入正确的 11 位手机号"}
    db = _db()
    # 检查手机号是否已被绑定
    existing = db.execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone()
    if existing:
        db.close()
        return {"error": "该手机号已被绑定"}
    try:
        token = uuid.uuid4().hex
        db.execute(
            "INSERT INTO users (username, password_hash, token, phone, display_name) VALUES (?,?,?,?,?)",
            (username, hash_password(password), token, phone, display_name or username)
        )
        db.commit()
        user = db.execute(
            "SELECT id,username,token,display_name,avatar,phone FROM users WHERE username=?",
            (username,)
        ).fetchone()
        db.close()
        return {"ok": True, "user": {
            "id": user["id"], "username": user["username"],
            "token": user["token"], "display_name": user["display_name"],
            "avatar": user["avatar"], "phone": user["phone"]
        }}
    except sqlite3.IntegrityError:
        db.close()
        return {"error": "用户名已被注册"}


def login(username: str, password: str) -> dict:
    db = _db()
    user = db.execute(
        "SELECT id,username,password_hash FROM users WHERE username=?",
        (username,)
    ).fetchone()
    if not user or user["password_hash"] != hash_password(password):
        db.close()
        return {"error": "用户名或密码错误"}
    token = uuid.uuid4().hex
    db.execute("UPDATE users SET token=? WHERE id=?", (token, user["id"]))
    db.commit()
    user_full = db.execute(
        "SELECT id,username,display_name,avatar,phone FROM users WHERE id=?",
        (user["id"],)
    ).fetchone()
    db.close()
    return {"ok": True, "user": {
        "id": user_full["id"], "username": user_full["username"],
        "token": token, "display_name": user_full["display_name"],
        "avatar": user_full["avatar"], "phone": user_full["phone"]
    }}


def get_user_by_token(token: str) -> dict | None:
    db = _db()
    user = db.execute(
        "SELECT id,username,display_name,avatar,phone,bio,created_at FROM users WHERE token=?",
        (token,)
    ).fetchone()
    db.close()
    if not user:
        return None
    return {"id": user["id"], "username": user["username"],
            "display_name": user["display_name"] or user["username"],
            "avatar": user["avatar"], "phone": user["phone"],
            "bio": user["bio"], "created_at": user["created_at"]}


def update_profile(token: str, display_name: str = "", avatar: str = "",
                   bio: str = "") -> dict:
    user = get_user_by_token(token)
    if not user:
        return {"error": "未登录"}
    db = _db()
    if display_name:
        db.execute("UPDATE users SET display_name=? WHERE id=?",
                   (display_name, user["id"]))
    if avatar:
        db.execute("UPDATE users SET avatar=? WHERE id=?",
                   (avatar, user["id"]))
    if bio:
        db.execute("UPDATE users SET bio=? WHERE id=?",
                   (bio, user["id"]))
    db.commit()
    db.close()
    return {"ok": True}


def get_profile(token: str) -> dict:
    user = get_user_by_token(token)
    if not user:
        return {"error": "未登录"}
    # 统计
    db = _db()
    post_count = db.execute("SELECT COUNT(*) FROM posts WHERE user_id=?",
                            (user["id"],)).fetchone()[0]
    db.close()
    return {"user": user, "stats": {"posts": post_count, "version": "2.0"}}


def create_post(token: str, content: str, images: list[str] = None,
                poem_ref: str = "") -> dict:
    user = get_user_by_token(token)
    if not user:
        return {"error": "未登录"}
    if not content.strip() and not (images and len(images) > 0):
        return {"error": "内容不能为空"}
    db = _db()
    db.execute(
        "INSERT INTO posts (user_id, content, images, poem_ref) VALUES (?,?,?,?)",
        (user["id"], content, json.dumps(images or []), poem_ref)
    )
    db.commit()
    post_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    db.close()
    return {"ok": True, "post_id": post_id}


def get_posts(token: str = "", offset: int = 0, limit: int = 20) -> dict:
    db = _db()
    posts = db.execute(
        """SELECT p.id, p.content, p.images, p.poem_ref, p.like_count, p.created_at,
                  u.username, u.display_name, u.avatar
           FROM posts p JOIN users u ON p.user_id = u.id
           ORDER BY p.id DESC LIMIT ? OFFSET ?""",
        (limit, offset)
    ).fetchall()
    results = []
    current_user_id = None
    if token:
        user = get_user_by_token(token)
        if user:
            current_user_id = user["id"]

    for p in posts:
        liked = False
        if current_user_id:
            liked = db.execute(
                "SELECT 1 FROM likes WHERE user_id=? AND post_id=?",
                (current_user_id, p["id"])
            ).fetchone() is not None
        results.append({
            "id": p["id"],
            "content": p["content"],
            "images": json.loads(p["images"]) if p["images"] else [],
            "poem_ref": p["poem_ref"],
            "like_count": p["like_count"],
            "liked": liked,
            "created_at": p["created_at"],
            "user": {"username": p["username"],
                     "display_name": p["display_name"] or p["username"],
                     "avatar": p["avatar"]},
        })
    total = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    db.close()
    return {"posts": results, "total": total, "has_more": offset + limit < total}


def toggle_like(token: str, post_id: int) -> dict:
    user = get_user_by_token(token)
    if not user:
        return {"error": "未登录"}
    db = _db()
    existing = db.execute(
        "SELECT 1 FROM likes WHERE user_id=? AND post_id=?",
        (user["id"], post_id)
    ).fetchone()
    if existing:
        db.execute("DELETE FROM likes WHERE user_id=? AND post_id=?",
                   (user["id"], post_id))
        db.execute("UPDATE posts SET like_count=MAX(0,like_count-1) WHERE id=?",
                   (post_id,))
        liked = False
    else:
        db.execute("INSERT INTO likes (user_id, post_id) VALUES (?,?)",
                   (user["id"], post_id))
        db.execute("UPDATE posts SET like_count=like_count+1 WHERE id=?",
                   (post_id,))
        liked = True
    db.commit()
    count = db.execute("SELECT like_count FROM posts WHERE id=?",
                       (post_id,)).fetchone()[0]
    db.close()
    return {"ok": True, "liked": liked, "like_count": count}
