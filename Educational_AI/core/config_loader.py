"""
Config Loader - يقرأ ملف config.yaml ويوفر access سهل لكل الإعدادات
Singleton pattern عشان الملف يتقرأ مرة واحدة بس
"""
import os
import yaml

_CONFIG_CACHE = None
_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")


def _load_config():
    """قراءة ملف config.yaml مرة واحدة وتخزينه"""
    global _CONFIG_CACHE
    if _CONFIG_CACHE is None:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            _CONFIG_CACHE = yaml.safe_load(f)
    return _CONFIG_CACHE


def get_config():
    """إرجاع كل الـ config ككائن dict"""
    return _load_config()


# ===== Domain =====
def get_domain():
    return _load_config()["domain"]


def get_domain_name(lang="ar"):
    d = get_domain()
    return d["name"] if lang == "ar" else d["name_en"]


def get_rejection_message(lang="ar"):
    d = get_domain()
    key = "rejection_message_ar" if lang == "ar" else "rejection_message_en"
    return d[key].format(domain_name=d["name"] if lang == "ar" else d["name_en"])


# ===== Auth =====
def get_auth_config():
    return _load_config()["auth"]


# ===== Database =====
def get_database_config():
    return _load_config()["database"]


def get_database_path():
    return _load_config()["database"]["path"]


# ===== Scoring =====
def get_scoring():
    return _load_config()["scoring"]


# ===== Levels =====
def get_levels():
    return _load_config()["levels"]


def get_level_for_score(score):
    levels = get_levels()
    current_level = levels[0]
    for level in levels:
        if score >= level["min_score"]:
            current_level = level
    return current_level


def get_level_emoji(level_name):
    for level in get_levels():
        if level["name"] == level_name:
            return level["emoji"]
    return "🌱"


def get_max_level_score():
    levels = get_levels()
    return levels[-1]["min_score"] if levels else 100


# ===== Router =====
def get_routes():
    return _load_config()["router"]["routes"]


def get_follow_up_keywords():
    return _load_config()["router"]["follow_up_keywords"]


def build_routing_rules():
    routes = get_routes()
    rules = []
    for i, route in enumerate(routes, 1):
        rules.append(
            f"{i}. {route['description']} (e.g. '{route['examples']}'): "
            f"set selected_agent to '{route['name']}'."
        )
    return "\n            ".join(rules)


# ===== Quiz =====
def get_quiz_config():
    return _load_config()["quiz"]


def get_quiz_triggers():
    return _load_config()["quiz"]["triggers"]


# ===== LLM =====
def get_llm_config():
    return _load_config()["llm"]


def get_provider_models(provider=None):
    llm_cfg = get_llm_config()
    provider = provider or llm_cfg["default_provider"]
    providers = llm_cfg.get("providers", {})
    if provider in providers:
        models = providers[provider].get("models", [])
        return sorted(models, key=lambda m: m.get("priority", 99))
    return []


# ===== RAG =====
def get_rag_config():
    return _load_config()["rag"]


# ===== Memory =====
def get_memory_config():
    return _load_config()["memory"]


# ===== Teaching =====
def get_teaching_config():
    return _load_config()["teaching"]


# ===== Conversation =====
def get_conversation_config():
    return _load_config()["conversation"]


# ===== Search =====
def get_search_config():
    return _load_config()["search"]


# ===== Messages =====
def get_messages():
    return _load_config()["messages"]


def get_message(key, **kwargs):
    """إرجاع رسالة معينة مع استبدال المتغيرات"""
    msg = get_messages().get(key, "")
    if kwargs:
        try:
            return msg.format(**kwargs)
        except (KeyError, IndexError):
            return msg
    return msg


# ===== Language =====
def get_language_config():
    return _load_config()["language"]


# ===== Paths =====
def get_paths():
    return _load_config().get("paths", {})


def reload_config():
    global _CONFIG_CACHE
    _CONFIG_CACHE = None
    return _load_config()
