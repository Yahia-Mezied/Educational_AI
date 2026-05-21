from core.tools import get_web_search_tool
from core.config_loader import get_follow_up_keywords

# شركات ومصطلحات تقنية معروفة — لو الراوتر أخطأ، نصلح المسار تلقائياً
TECH_ENTITIES = [
    "google", "جوجل", "openai", "microsoft", "مايكروسوفت", "apple", "meta",
    "facebook", "tesla", "amazon", "nvidia", "deepmind", "anthropic",
    "hugging face", "stability ai", "midjourney", "github", "gitlab",
    "ibm", "intel", "amd", "samsung", "huawei", "huawei",
    "chatgpt", "gemini", "copilot", "claude", "llama", "bert", "gpt",
    "bard", "dall-e", "stable diffusion", "whisper",
]

class KnowledgeAgent:
    def __init__(self, rag_engine):
        self.rag_engine = rag_engine
        self.web_search = get_web_search_tool()
        # كلمات المتابعة من الـ config بدل ما تكون ثابتة
        self.follow_up_keywords = [kw.lower() for kw in get_follow_up_keywords()]

    def _is_greeting_only(self, keyword):
        """التحقق مما إذا كان النص مجرد تحية/سلام فقط وليس سؤالاً حقيقياً"""
        greeting_patterns = [
            "hello", "hi", "hey", "hola", "مرحبا", "السلام", "اهلا", "هاي",
            "صباح", "مساء", "good morning", "good evening", "how are you",
            "ازيك", "عامل ايه", "كيف الحال", "what's up", "sup",
            "thanks", "thank you", "شكرا", "bye", "وداعا", "مع السلامة",
        ]
        keyword_lower = keyword.lower().strip()
        for pattern in greeting_patterns:
            if keyword_lower == pattern or keyword_lower.startswith(pattern):
                return True
        return False

    def _is_tech_entity(self, keyword):
        """التحقق مما إذا كان النص يشير لشركة/تقنية معروفة في المجال"""
        keyword_lower = keyword.lower().strip()
        for entity in TECH_ENTITIES:
            if entity in keyword_lower:
                return True
        return False

    def gather_information(self, route_decision, query_text=None, current_topic=None, user_id=None):
        # لو الكلمة المفتاحية فاضية أو عامة، نستخدم الموضوع النشط أو النص الأصلي
        keyword = route_decision.optimized_keyword
        if (not keyword or keyword.lower() in self.follow_up_keywords or keyword.strip() == "") and current_topic:
            keyword = current_topic
        if not keyword or not keyword.strip():
            keyword = query_text or ""

        selected = route_decision.selected_agent

        # تصحيح تلقائي: لو الراوتر قال out_of_domain بس الكلمة عن شركة تقنية → search_path
        if selected == "out_of_domain" and self._is_tech_entity(keyword):
            print(f"[KNOWLEDGE] Router said out_of_domain but '{keyword}' is a tech entity — switching to search_path")
            selected = "search_path"

        # تصحيح تلقائي: لو الراوتر قال general_chat بس الكلمة مش مجرد تحية → rag_path
        if selected == "general_chat" and not self._is_greeting_only(keyword):
            print(f"[KNOWLEDGE] Router said general_chat but '{keyword}' is not a greeting — switching to rag_path fallback")
            selected = "rag_path"

        if selected == "rag_path":
            results = self.rag_engine.search(keyword, user_id=user_id)
            if results:
                return "\n---\n".join(results)
            # RAG لم يجد شيئاً — نجرب web search
            if self._is_tech_entity(keyword):
                print(f"[KNOWLEDGE] RAG found nothing for '{keyword}', trying web search")
                try:
                    results = self.web_search.invoke(keyword)
                    return f"EXTERNAL_WEB_SEARCH_RESULT: {results}"
                except Exception as e:
                    return f"Could not connect to the internet. Error: {e}"
            # لا RAG ولا web — نعطي التوتور إشارة واضحة
            return "NO_DOCUMENTS_FOUND: Answer using your own knowledge. Do NOT give a generic greeting."

        elif selected == "search_path":
            try:
                results = self.web_search.invoke(keyword)
                return f"EXTERNAL_WEB_SEARCH_RESULT: {results}"
            except Exception as e:
                return f"Could not connect to the internet. Error: {e}"

        elif selected == "out_of_domain":
            # وصلنا هنا يعني الكلمة فعلاً خارج المجال (مش شركة تقنية)
            return "OUT_OF_DOMAIN_TOPIC: DO NOT EXPLAIN."

        # general_chat مع تحية حقيقية
        return "GENERAL_CHAT: The student is just greeting. Respond warmly."