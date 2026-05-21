from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os
from core.config_loader import get_llm_config, get_provider_models

# تحميل المفاتيح من ملف .env
load_dotenv()

def get_llm(model_name=None, temperature=None, max_tokens=None):
    """
    إنشاء LLM instance بإعدادات من الـ config.
    يدعم fallback: لو موديل فشل، يجرب اللي بعده حسب الـ priority.
    """
    llm_cfg = get_llm_config()
    
    # القيم من الـ config أو القيم الممررة
    temp = temperature if temperature is not None else llm_cfg["default_temperature"]
    tokens = max_tokens if max_tokens is not None else llm_cfg["default_max_tokens"]
    timeout = llm_cfg.get("request_timeout", 30)
    provider = llm_cfg["default_provider"]
    
    # الموديلات المتاحة من الـ config (مرتبة حسب الـ priority)
    available_models = get_provider_models(provider)
    model_names_dict = {m["name"]: m["label"] for m in available_models}
    
    # النموذج الافتراضي (يمكن تغييره من .env أو الـ config)
    default_model = os.getenv("GROQ_MODEL")
    if not default_model and available_models:
        default_model = available_models[0]["name"]  # أعلى priority
    
    # استخدام النموذج المحدد أو الافتراضي
    model_to_use = model_name or default_model
    
    # إذا كان النموذج المطلوب غير متوفر، استخدم الافتراضي
    if model_to_use not in model_names_dict:
        print(f"⚠️ النموذج {model_to_use} غير معروف، استخدام {default_model} بدلاً منه")
        model_to_use = default_model
    
    print(f"[MODEL] Using model: {model_to_use} ({model_names_dict.get(model_to_use, 'unknown')})")
    
    # حالياً ندعم Groq بس - الـ structure جاهز لإضافة providers تانية
    if provider == "groq":
        return ChatGroq(
            model=model_to_use,
            temperature=temp,
            max_tokens=tokens,
            request_timeout=timeout
        )
    else:
        # fallback لـ Groq لو الـ provider مش معروف
        print(f"⚠️ Provider '{provider}' غير مدعوم حالياً، استخدام Groq")
        return ChatGroq(
            model=model_to_use,
            temperature=temp,
            max_tokens=tokens,
            request_timeout=timeout
        )


def get_llm_with_fallback(temperature=None, max_tokens=None):
    """
    يحاول إنشاء LLM مع fallback تلقائي بين الموديلات.
    لو موديل فشل، يجرب اللي بعده.
    """
    llm_cfg = get_llm_config()
    provider = llm_cfg["default_provider"]
    models = get_provider_models(provider)
    
    temp = temperature if temperature is not None else llm_cfg["default_temperature"]
    tokens = max_tokens if max_tokens is not None else llm_cfg["default_max_tokens"]
    timeout = llm_cfg.get("request_timeout", 30)
    
    for model_info in models:
        try:
            llm = ChatGroq(
                model=model_info["name"],
                temperature=temp,
                max_tokens=tokens,
                request_timeout=timeout
            )
            try:
                llm.get_num_tokens("test")
            except NotImplementedError:
                pass
            print(f"[MODEL] ✅ Successfully connected to: {model_info['name']}")
            return llm
        except Exception as e:
            print(f"[MODEL] ❌ Failed {model_info['name']}: {e}")
            continue
    
    # لو كل الموديلات فشلت، ارجع الأول كـ default
    print("[MODEL] ⚠️ All models failed, returning default without testing")
    return ChatGroq(
        model=models[0]["name"] if models else "llama-3.3-70b-versatile",
        temperature=temp,
        max_tokens=tokens,
        request_timeout=timeout
    )