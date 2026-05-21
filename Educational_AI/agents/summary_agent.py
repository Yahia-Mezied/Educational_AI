from langchain_core.prompts import ChatPromptTemplate
from core.llm_factory import get_llm
from core.config_loader import get_memory_config, get_domain_name
from core import database as db
from pydantic import BaseModel, Field


class ConversationSummary(BaseModel):
    summary: str = Field(description="A concise summary of the conversation in the same language used by the student")


class SummaryAgent:
    def __init__(self):
        self.llm = get_llm()
        self.structured_llm = self.llm.with_structured_output(ConversationSummary)
        self.memory_cfg = get_memory_config()
        domain = get_domain_name("en")
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a conversation summarizer for an educational AI tutor specialized in {domain}.
            
            Summarize the following tutoring conversation in 3-4 sentences.
            Focus on:
            1. What topics were discussed
            2. The student's understanding level (did they understand or struggle?)
            3. Key concepts that were explained
            4. Any quiz results (passed/failed)
            
            Write the summary in the SAME LANGUAGE the student used (Arabic or English).
            Keep it concise but informative."""),
            ("human", "Conversation to summarize:\n{conversation}")
        ])
        self.chain = self.prompt | self.structured_llm

    def summarize_messages(self, messages):
        """
        تلخيص قائمة رسائل.
        messages: list of dicts with 'role' and 'content'
        """
        if not messages:
            return ""
        
        # تنسيق الرسائل كنص
        conv_text = ""
        for msg in messages:
            role = "Student" if msg["role"] == "user" else "Tutor"
            conv_text += f"{role}: {msg['content']}\n"
        
        try:
            result = self.chain.invoke({"conversation": conv_text})
            return result.summary
        except Exception as e:
            # لو الـ LLM فشل، نعمل ملخص بسيط بناءً على المواضيع المذكورة
            print(f"[SUMMARY] Error generating summary: {e}")
            # Extract key phrases from user messages (first 80 chars each, up to 3 messages)
            user_messages = [m["content"][:80] for m in messages if m["role"] == "user"]
            if user_messages:
                topics_summary = " | ".join(user_messages[:3])
                return f"محادثة عن: {topics_summary}"
            return "محادثة تعليمية"

    def auto_summarize_if_needed(self, user_id, session_id):
        """
        يعمل summary تلقائي لو عدد الرسائل الغير ملخصة وصل للحد المطلوب.
        Returns: True لو عمل summary, False لو لسه مش محتاج
        """
        interval = self.memory_cfg.get("auto_summary_interval", 5)
        
        # جيب آخر message id اتلخص
        last_id = db.get_last_summary_message_id(user_id, session_id)
        
        # جيب الرسائل اللي بعده
        unsummarized = db.get_unsummarized_messages(user_id, session_id, after_id=last_id)
        
        if len(unsummarized) >= interval:
            # عمل summary
            summary_text = self.summarize_messages(unsummarized)
            db.save_chat_summary(user_id, session_id, summary_text, len(unsummarized))
            print(f"[SUMMARY] Auto-summarized {len(unsummarized)} messages for user {user_id}")
            return True
        
        return False

    def summarize_remaining(self, user_id, session_id):
        """
        تلخيص الرسائل المتبقية (يُستدعى عند الـ logout أو بدء session جديد)
        """
        last_id = db.get_last_summary_message_id(user_id, session_id)
        unsummarized = db.get_unsummarized_messages(user_id, session_id, after_id=last_id)
        
        if unsummarized:
            summary_text = self.summarize_messages(unsummarized)
            db.save_chat_summary(user_id, session_id, summary_text, len(unsummarized))
            print(f"[SUMMARY] Summarized remaining {len(unsummarized)} messages for user {user_id}")
            return True
        return False

    def build_memory_context(self, user_id):
        """
        بناء سياق الذاكرة من الملخصات السابقة.
        يُستخدم في بداية كل محادثة عشان الـ tutor يفضل فاكر.
        """
        max_summaries = self.memory_cfg.get("max_summaries_in_context", 10)
        summaries = db.get_chat_summaries(user_id, limit=max_summaries)
        
        if not summaries:
            return ""
        
        context_parts = []
        for s in summaries:
            context_parts.append(f"[Session {s['created_at']}]: {s['summary']}")
        
        return "\n".join(context_parts)
