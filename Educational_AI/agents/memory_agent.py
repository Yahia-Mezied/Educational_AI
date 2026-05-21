"""
Memory Agent - إدارة بروفايل الطالب باستخدام SQLite
"""
from contracts import StudentProfile
from core.config_loader import get_level_for_score
from core import database as db


class MemoryAgent:
    def __init__(self):
        pass  # لا حاجة لملفات - كل حاجة في الـ DB

    def get_profile(self, user_id):
        """جلب بروفايل الطالب من الـ DB"""
        profile_data = db.get_profile(user_id)
        
        if not profile_data:
            return StudentProfile()
        
        return StudentProfile(
            student_level=profile_data.get("student_level", "مبتدئ"),
            mastered_topics=profile_data.get("mastered_topics", []),
            struggling_topics=profile_data.get("struggling_topics", {}),
            current_topic=profile_data.get("current_topic"),
            score=profile_data.get("score", 0),
            streak_count=profile_data.get("streak_count", 0)
        )

    def update_profile(self, user_id, new_profile):
        """تحديث بروفايل الطالب في الـ DB"""
        # حساب المستوى ديناميكياً من الـ config
        level_info = get_level_for_score(new_profile.score)
        new_profile.student_level = level_info["name"]
        
        # تحديث البروفايل الأساسي
        db.update_profile(
            user_id,
            student_level=new_profile.student_level,
            score=new_profile.score,
            streak_count=new_profile.streak_count,
            current_topic=new_profile.current_topic
        )
        
        # تحديث المواضيع المتقنة
        for topic in new_profile.mastered_topics:
            db.add_mastered_topic(user_id, topic)
        
        # تحديث المواضيع الصعبة (حذف المواضيع التي تم حلها ثم تحديث/إضافة الباقي)
        current_profile_data = db.get_profile(user_id)
        if current_profile_data and "struggling_topics" in current_profile_data:
            for old_topic in current_profile_data["struggling_topics"]:
                if old_topic not in new_profile.struggling_topics:
                    db.remove_struggling_topic(user_id, old_topic)

        for topic, count in new_profile.struggling_topics.items():
            db.update_struggling_topic(user_id, topic, count)

    def save_quiz_record(self, user_id, topic, question, answer, is_correct, difficulty=None, score_change=0):
        """حفظ سجل كويز في الـ DB"""
        db.save_quiz_entry(user_id, topic, question, answer, is_correct, difficulty, score_change)

    def get_quiz_history(self, user_id, topic=None):
        """جلب تاريخ الكويز"""
        return db.get_quiz_history(user_id, topic)

    def get_quiz_stats(self, user_id):
        """إحصائيات الكويز"""
        return db.get_quiz_stats(user_id)