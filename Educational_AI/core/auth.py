"""
Authentication Module - تسجيل الدخول والتسجيل وتشفير كلمات المرور
"""
import bcrypt
import re
from core.config_loader import get_auth_config, get_message
from core import database as db


def hash_password(password):
    """تشفير كلمة المرور باستخدام bcrypt (adaptive hashing)"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, stored_hash, salt=None):
    """التحقق من كلمة المرور.
    يدعم كلاً من bcrypt (الجديد) و SHA-256 (القديم للترقية التدريجية).
    """
    # محاولة التحقق عبر bcrypt أولاً
    try:
        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except (ValueError, AttributeError):
        pass

    # fallback للتوافق مع كلمات المرور القديمة (SHA-256 + salt)
    if salt:
        import hashlib
        legacy_hash = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
        if legacy_hash == stored_hash:
            return True

    return False


def validate_academic_id(academic_id):
    """التحقق من صحة الرقم الأكاديمي من الـ config"""
    auth_cfg = get_auth_config()
    pattern = auth_cfg.get("academic_id_pattern", r"^\d{9}$")
    return bool(re.match(pattern, academic_id))


def validate_password(password):
    """التحقق من صحة كلمة المرور من الـ config"""
    auth_cfg = get_auth_config()
    min_len = auth_cfg.get("min_password_length", 6)
    max_len = auth_cfg.get("max_password_length", 50)
    return min_len <= len(password) <= max_len


def signup(name, academic_id, password):
    """
    تسجيل مستخدم جديد.
    Returns: (success: bool, message: str, user_id: int|None)
    """
    auth_cfg = get_auth_config()
    
    # التحقق من الاسم
    name = name.strip()
    if not name:
        return False, "يرجى إدخال الاسم", None
    
    # التحقق من الرقم الأكاديمي
    if not validate_academic_id(academic_id):
        msg = get_message(
            "invalid_academic_id",
            length=auth_cfg.get("academic_id_length", 9)
        )
        return False, msg, None
    
    # التحقق من كلمة المرور
    if not validate_password(password):
        msg = get_message(
            "password_too_short",
            min_length=auth_cfg.get("min_password_length", 6)
        )
        return False, msg, None
    
    # التحقق من عدم وجود المستخدم
    existing = db.get_user_by_academic_id(academic_id)
    if existing:
        return False, get_message("academic_id_exists"), None
    
    # إنشاء المستخدم — bcrypt hash, salt لم يعد ضرورياً لكن نتركه للتوافق
    pwd_hash = hash_password(password)
    salt = ""  # bcrypt يخزن salt داخلياً
    user_id = db.create_user(name, academic_id, pwd_hash, salt)
    
    if user_id:
        msg = get_message("signup_success", name=name)
        return True, msg, user_id
    else:
        return False, get_message("academic_id_exists"), None


def login(academic_id, password):
    """
    تسجيل الدخول.
    Returns: (success: bool, message: str, user_data: dict|None)
    """
    # التحقق من الرقم الأكاديمي
    if not validate_academic_id(academic_id):
        auth_cfg = get_auth_config()
        msg = get_message(
            "invalid_academic_id",
            length=auth_cfg.get("academic_id_length", 9)
        )
        return False, msg, None
    
    # البحث عن المستخدم
    user = db.get_user_by_academic_id(academic_id)
    if not user:
        return False, get_message("wrong_credentials"), None
    
    # التحقق من كلمة المرور (يدعم bcrypt و legacy SHA-256)
    if not verify_password(password, user["password_hash"], user.get("salt")):
        return False, get_message("wrong_credentials"), None
    
    # ترقية صامتة: لو المستخدم يستخدم SHA-256 قديم، نرقيه لـ bcrypt
    if user.get("salt") and user["salt"]:
        new_hash = hash_password(password)
        db.upgrade_password_hash(user["id"], new_hash)

    msg = get_message("login_success", name=user["name"])
    return True, msg, {
        "id": user["id"],
        "name": user["name"],
        "academic_id": user["academic_id"]
    }
