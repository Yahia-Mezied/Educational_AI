"""
Database Module - SQLite database لتخزين بيانات المستخدمين والمحادثات
"""
import sqlite3
import os
from datetime import datetime
from core.config_loader import get_database_path


def _get_connection():
    """إنشاء اتصال بقاعدة البيانات"""
    db_path = get_database_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # عشان نقدر نوصل للـ columns بالاسم
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database():
    """إنشاء كل الجداول لو مش موجودة"""
    conn = _get_connection()
    cursor = conn.cursor()
    
    # جدول المستخدمين
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            academic_id TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # بروفايل الطالب
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            student_level TEXT DEFAULT 'مبتدئ',
            score INTEGER DEFAULT 0,
            streak_count INTEGER DEFAULT 0,
            current_topic TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # المواضيع اللي أتقنها
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mastered_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            mastered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE(user_id, topic)
        )
    """)
    
    # المواضيع اللي بيعاني فيها
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS struggling_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            attempt_count INTEGER DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE(user_id, topic)
        )
    """)
    
    # رسائل الشات
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # ملخصات المحادثات
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id TEXT NOT NULL,
            summary TEXT NOT NULL,
            message_count INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # تاريخ الكويز
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            question TEXT NOT NULL,
            student_answer TEXT NOT NULL,
            is_correct BOOLEAN NOT NULL,
            difficulty TEXT,
            score_change INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully.")


# ===== User Operations =====

def create_user(name, academic_id, password_hash, salt):
    """إنشاء مستخدم جديد + بروفايل فارغ"""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (name, academic_id, password_hash, salt) VALUES (?, ?, ?, ?)",
            (name, academic_id, password_hash, salt)
        )
        user_id = cursor.lastrowid
        
        # إنشاء بروفايل فارغ
        cursor.execute(
            "INSERT INTO profiles (user_id) VALUES (?)",
            (user_id,)
        )
        
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None  # الرقم الأكاديمي موجود بالفعل
    finally:
        conn.close()


def get_user_by_academic_id(academic_id):
    """جلب بيانات المستخدم بالرقم الأكاديمي"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE academic_id = ?", (academic_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_user_by_id(user_id):
    """جلب بيانات المستخدم بالمعرف"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def upgrade_password_hash(user_id, new_hash):
    """ترقية كلمة المرور من SHA-256 إلى bcrypt (صامتة)"""
    conn = _get_connection()
    try:
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = '' WHERE id = ?",
            (new_hash, user_id)
        )
        conn.commit()
    finally:
        conn.close()


# ===== Profile Operations =====

def get_profile(user_id):
    """جلب بروفايل الطالب مع المواضيع"""
    conn = _get_connection()
    try:
        # البروفايل الأساسي
        profile_row = conn.execute(
            "SELECT * FROM profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        
        if not profile_row:
            return None
        
        profile = dict(profile_row)
        
        # المواضيع المتقنة
        mastered = conn.execute(
            "SELECT topic FROM mastered_topics WHERE user_id = ? ORDER BY mastered_at",
            (user_id,)
        ).fetchall()
        profile["mastered_topics"] = [row["topic"] for row in mastered]
        
        # المواضيع الصعبة
        struggling = conn.execute(
            "SELECT topic, attempt_count FROM struggling_topics WHERE user_id = ?",
            (user_id,)
        ).fetchall()
        profile["struggling_topics"] = {row["topic"]: row["attempt_count"] for row in struggling}
        
        return profile
    finally:
        conn.close()


def update_profile(user_id, student_level, score, streak_count, current_topic=None):
    """تحديث البروفايل الأساسي"""
    conn = _get_connection()
    try:
        conn.execute(
            """UPDATE profiles 
               SET student_level = ?, score = ?, streak_count = ?, current_topic = ?
               WHERE user_id = ?""",
            (student_level, score, streak_count, current_topic, user_id)
        )
        conn.commit()
    finally:
        conn.close()


def add_mastered_topic(user_id, topic):
    """إضافة موضوع متقن"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO mastered_topics (user_id, topic) VALUES (?, ?)",
            (user_id, topic)
        )
        conn.commit()
    finally:
        conn.close()


def remove_struggling_topic(user_id, topic):
    """حذف موضوع من المواضيع الصعبة"""
    conn = _get_connection()
    try:
        conn.execute(
            "DELETE FROM struggling_topics WHERE user_id = ? AND topic = ?",
            (user_id, topic)
        )
        conn.commit()
    finally:
        conn.close()


def update_struggling_topic(user_id, topic, attempt_count):
    """تحديث أو إضافة موضوع صعب"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT id FROM struggling_topics WHERE user_id = ? AND topic = ?",
            (user_id, topic)
        ).fetchone()
        
        if row:
            conn.execute(
                "UPDATE struggling_topics SET attempt_count = ? WHERE id = ?",
                (attempt_count, row["id"])
            )
        else:
            conn.execute(
                "INSERT INTO struggling_topics (user_id, topic, attempt_count) VALUES (?, ?, ?)",
                (user_id, topic, attempt_count)
            )
        conn.commit()
    finally:
        conn.close()


# ===== Chat Operations =====

def save_chat_message(user_id, session_id, role, content):
    """حفظ رسالة شات"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO chat_messages (user_id, session_id, role, content) VALUES (?, ?, ?, ?)",
            (user_id, session_id, role, content)
        )
        conn.commit()
    finally:
        conn.close()


def get_chat_messages(user_id, session_id):
    """جلب رسائل جلسة معينة"""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT role, content, timestamp FROM chat_messages WHERE user_id = ? AND session_id = ? ORDER BY timestamp ASC, id ASC",
            (user_id, session_id)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_user_sessions(user_id, limit=10):
    """جلب قائمة بجلسات المستخدم مرتبة من الأحدث للأقدم"""
    conn = _get_connection()
    try:
        # Group by session_id to get the latest activity time and message count
        rows = conn.execute(
            """SELECT session_id, MAX(timestamp) as last_msg_time, COUNT(id) as msg_count 
               FROM chat_messages 
               WHERE user_id = ? 
               GROUP BY session_id 
               ORDER BY last_msg_time DESC 
               LIMIT ?""",
            (user_id, limit)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()

def delete_session(user_id, session_id):
    """حذف جلسة محادثة معينة"""
    conn = _get_connection()
    try:
        conn.execute(
            "DELETE FROM chat_messages WHERE user_id = ? AND session_id = ?",
            (user_id, session_id)
        )
        conn.execute(
            "DELETE FROM chat_summaries WHERE user_id = ? AND session_id = ?",
            (user_id, session_id)
        )
        conn.commit()
    finally:
        conn.close()

def get_recent_messages(user_id, limit=30):
    """جلب آخر رسائل للمستخدم من جميع الجلسات"""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT role, content, timestamp FROM chat_messages WHERE user_id = ? ORDER BY timestamp DESC, id DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        return [dict(row) for row in reversed(rows)]  # نرجعها بالترتيب الزمني الصحيح
    finally:
        conn.close()


def get_unsummarized_messages(user_id, session_id, after_id=0):
    """جلب الرسائل اللي ملحقتش تتلخص"""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT id, role, content FROM chat_messages WHERE user_id = ? AND session_id = ? AND id > ? ORDER BY timestamp ASC, id ASC",
            (user_id, session_id, after_id)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_message_count(user_id, session_id):
    """عدد الرسائل في جلسة معينة"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM chat_messages WHERE user_id = ? AND session_id = ?",
            (user_id, session_id)
        ).fetchone()
        return row["cnt"]
    finally:
        conn.close()


# ===== Summary Operations =====

def save_chat_summary(user_id, session_id, summary, message_count):
    """حفظ ملخص محادثة"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO chat_summaries (user_id, session_id, summary, message_count) VALUES (?, ?, ?, ?)",
            (user_id, session_id, summary, message_count)
        )
        conn.commit()
    finally:
        conn.close()


def get_chat_summaries(user_id, limit=10):
    """جلب آخر ملخصات المحادثات"""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT summary, session_id, created_at FROM chat_summaries WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        return [dict(row) for row in reversed(rows)]  # نرجعها بالترتيب الزمني
    finally:
        conn.close()


def get_last_summary_message_id(user_id, session_id):
    """جلب آخر message id اتلخص في الجلسة"""
    conn = _get_connection()
    try:
        # نحسب عدد الرسائل اللي اتلخصت
        row = conn.execute(
            "SELECT COALESCE(SUM(message_count), 0) as total FROM chat_summaries WHERE user_id = ? AND session_id = ?",
            (user_id, session_id)
        ).fetchone()
        total_summarized = row["total"]
        
        if total_summarized == 0:
            return 0
        
        # نجيب الـ id بتاع آخر رسالة اتلخصت
        row = conn.execute(
            "SELECT id FROM chat_messages WHERE user_id = ? AND session_id = ? ORDER BY timestamp ASC, id ASC LIMIT 1 OFFSET ?",
            (user_id, session_id, total_summarized - 1)
        ).fetchone()
        return row["id"] if row else 0
    finally:
        conn.close()


# ===== Quiz Operations =====

def save_quiz_entry(user_id, topic, question, student_answer, is_correct, difficulty=None, score_change=0):
    """حفظ سجل كويز"""
    conn = _get_connection()
    try:
        conn.execute(
            """INSERT INTO quiz_history 
               (user_id, topic, question, student_answer, is_correct, difficulty, score_change)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, topic, question, student_answer, is_correct, difficulty, score_change)
        )
        conn.commit()
    finally:
        conn.close()


def get_quiz_history(user_id, topic=None, limit=50):
    """جلب تاريخ الكويز"""
    conn = _get_connection()
    try:
        if topic:
            rows = conn.execute(
                "SELECT * FROM quiz_history WHERE user_id = ? AND topic = ? ORDER BY timestamp DESC, id DESC LIMIT ?",
                (user_id, topic, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM quiz_history WHERE user_id = ? ORDER BY timestamp DESC, id DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_quiz_stats(user_id):
    """إحصائيات الكويز"""
    conn = _get_connection()
    try:
        row = conn.execute(
            """SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_correct THEN 1 ELSE 0 END) as correct,
                SUM(CASE WHEN NOT is_correct THEN 1 ELSE 0 END) as wrong
               FROM quiz_history WHERE user_id = ?""",
            (user_id,)
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


# NOTE: init_database() is called explicitly from app.py on startup,
# NOT on import, to avoid side-effects during testing/analysis.
