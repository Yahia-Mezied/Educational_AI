from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import uuid
import re
import os
import sys
import arabic_reshaper
from bidi.algorithm import get_display

from core import database as db
from api.deps import get_current_user
from contracts import UserQuery, StudentProfile
from core.config_loader import get_language_config, get_scoring, get_message, get_domain_name

# Import Agents
from core.rag_engine import RAGEngine
from agents.memory_agent import MemoryAgent
from agents.router_agent import RouterAgent
from agents.knowledge_agent import KnowledgeAgent
from agents.tutor_agent import TutorAgent
from agents.guardrail_agent import GuardrailAgent
from agents.summary_agent import SummaryAgent

router = APIRouter()

# Initialize Agents Globally
sys_agents = {
    "rag": RAGEngine(),
    "mem": MemoryAgent(),
    "route": RouterAgent(),
    "know": None, # Needs rag and search, initialized below
    "tutor": TutorAgent(),
    "guard": GuardrailAgent(),
    "summary": SummaryAgent()
}
sys_agents["know"] = KnowledgeAgent(sys_agents["rag"])

lang_cfg = get_language_config()
scoring_cfg = get_scoring()

class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    active_topic: Optional[str] = None
    quiz_pending: bool = False
    quiz_topic: str = ""
    last_quiz_question: str = ""

class ChatResponse(BaseModel):
    answer: str
    session_id: str
    active_topic: Optional[str] = None
    quiz_pending: bool = False
    quiz_topic: str = ""
    last_quiz_question: str = ""
    score_change: int = 0
    is_blocked: bool = False

def build_conversation_context(chat_history):
    max_msg = 6
    max_len = 300
    if not chat_history:
        return ""
    recent = chat_history[-max_msg:]
    parts = []
    for m in recent:
        role = "Student" if m["role"] == "user" else "Tutor"
        content = m["content"][:max_len] + "..." if len(m["content"]) > max_len else m["content"]
        parts.append(f"{role}: {content}")
    return "\n".join(parts)

def calculate_score_change(quiz_result, quiz_difficulty=None):
    if quiz_result is True:
        base = scoring_cfg.get("correct_quiz_points", 10)
        if quiz_difficulty and quiz_difficulty in scoring_cfg.get("difficulty_multiplier", {}):
            return int(base * scoring_cfg["difficulty_multiplier"][quiz_difficulty])
        return base
    elif quiz_result is False:
        return scoring_cfg.get("wrong_quiz_penalty", -2)
    return 0

def apply_streak_bonus(prof, quiz_result):
    if quiz_result is True:
        prof.streak_count += 1
        threshold = scoring_cfg.get("streak_threshold", 3)
        bonus = scoring_cfg.get("streak_bonus", 5)
        if prof.streak_count >= threshold:
            prof.score += bonus
            prof.streak_count = 0
            return True
    elif quiz_result is False:
        prof.streak_count = 0
    return False

@router.post("/send", response_model=ChatResponse)
async def send_message(req: ChatRequest, background_tasks: BackgroundTasks, user_id: int = Depends(get_current_user)):
    user = db.get_user_by_id(user_id)
    # We can fetch profile which gives us what we need
    profile_data = db.get_profile(user_id)
    if not profile_data:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    session_id = req.session_id or str(uuid.uuid4())
    
    # Save user message
    db.save_chat_message(user_id, session_id, "user", req.query)
    
    # Get chat history for context
    chat_history = db.get_chat_messages(user_id, session_id)[:-1] # Exclude the one we just saved for context
    conv_context = build_conversation_context(chat_history)
    memory_context = sys_agents["summary"].build_memory_context(user_id)
    
    profile = StudentProfile(**profile_data)
    
    # Language detection
    arabic_pattern = lang_cfg.get("arabic_detection_pattern", r"[\u0600-\u06FF]")
    lang = "ar" if re.search(arabic_pattern, req.query) else "en"
    query_obj = UserQuery(query_text=req.query, language=lang)
    
    ans_text = ""
    score_change = 0
    is_blocked = False
    
    # Routing
    dec = sys_agents["route"].decide(
        query_obj,
        conversation_context=conv_context,
        current_topic=req.active_topic or "None"
    )
    
    if dec.selected_agent == "malicious":
        ans_text = get_message("malicious_detected")
        is_blocked = True
    else:
        info = sys_agents["know"].gather_information(dec, query_text=req.query, current_topic=req.active_topic, user_id=user_id)
        
        try:
            res = sys_agents["tutor"].generate_response(
                query=query_obj,
                raw_info=info,
                profile=profile,
                conversation_history=conv_context,
                current_topic=req.active_topic or "",
                quiz_mode=req.quiz_pending,
                quiz_topic=req.quiz_topic,
                session_memories=memory_context,
                student_name=user["name"] if user else "طالب"
            )
            
            ans_text = res.answer
            
            # Update Active Topic
            if res.current_topic and res.current_topic.lower() != "none":
                req.active_topic = res.current_topic
            
            # Quiz Logic
            new_prof = profile.model_copy(deep=True)
            if req.quiz_pending and res.quiz_result is not None:
                score_change = calculate_score_change(res.quiz_result, res.quiz_difficulty)
                new_prof.score += score_change
                if new_prof.score < 0:
                    new_prof.score = 0
                    
                got_bonus = apply_streak_bonus(new_prof, res.quiz_result)
                if got_bonus:
                    ans_text += get_message("streak_bonus_msg")
                    
                if res.quiz_result is True:
                    new_prof.mastered_topics.append(req.quiz_topic)
                    if req.quiz_topic in new_prof.struggling_topics:
                        del new_prof.struggling_topics[req.quiz_topic]
                else:
                    new_prof.struggling_topics[req.quiz_topic] = new_prof.struggling_topics.get(req.quiz_topic, 0) + 1
                
                # Async saves
                background_tasks.add_task(sys_agents["mem"].update_profile, user_id, new_prof)
                background_tasks.add_task(
                    sys_agents["mem"].save_quiz_record,
                    user_id=user_id, topic=req.quiz_topic, question=req.last_quiz_question,
                    answer=req.query, is_correct=res.quiz_result, difficulty=res.quiz_difficulty, score_change=score_change
                )
            
            # Next state
            if res.quiz_active:
                req.quiz_pending = True
                req.quiz_topic = res.current_topic or req.active_topic or ""
                req.last_quiz_question = ans_text
            else:
                req.quiz_pending = False
                req.quiz_topic = ""
                req.last_quiz_question = ""
                
            if not sys_agents["guard"].verify(ans_text):
                ans_text = get_message("content_blocked")
                is_blocked = True
                
        except Exception as ex:
            import traceback
            traceback.print_exc()
            fallback = get_message("fallback_prompt", domain=get_domain_name("ar"), query=req.query)
            raw_res = sys_agents["tutor"].llm.invoke(fallback)
            ans_text = raw_res.content
            if not sys_agents["guard"].verify(ans_text):
                ans_text = get_message("content_blocked")
                is_blocked = True
    
    # Save bot response
    db.save_chat_message(user_id, session_id, "assistant", ans_text)
    
    # Check if summary is needed
    background_tasks.add_task(sys_agents["summary"].auto_summarize_if_needed, user_id, session_id)

    return ChatResponse(
        answer=ans_text,
        session_id=session_id,
        active_topic=req.active_topic,
        quiz_pending=req.quiz_pending,
        quiz_topic=req.quiz_topic,
        last_quiz_question=req.last_quiz_question,
        score_change=score_change,
        is_blocked=is_blocked
    )

@router.get("/sessions", response_model=List[Dict[str, Any]])
async def get_sessions(user_id: int = Depends(get_current_user)):
    return db.get_user_sessions(user_id, limit=10)

@router.get("/session/{session_id}", response_model=List[Dict[str, Any]])
async def get_session_messages(session_id: str, user_id: int = Depends(get_current_user)):
    return db.get_chat_messages(user_id, session_id)

from fastapi import UploadFile, File
import os
import shutil

@router.post("/upload")
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...), user_id: int = Depends(get_current_user)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # التحقق من حجم الملف
    contents = await file.read()
    file_size = len(contents)
    
    # التحقق من نوع وحجم الملف
    is_valid, msg = sys_agents["rag"].validate_file(file.filename, file_size)
    if not is_valid:
        raise HTTPException(status_code=400, detail=msg)
    
    # حفظ الملف في مجلد الطالب الخاص
    user_docs_dir = sys_agents["rag"]._get_user_docs_dir(user_id)
    
    # تسمية الملف بـ UUID لتجنب التضارب
    import uuid as uuid_mod
    ext = os.path.splitext(file.filename)[1].lower()
    safe_filename = f"{uuid_mod.uuid4().hex[:12]}_{file.filename}"
    file_path = os.path.join(user_docs_dir, safe_filename)
    
    with open(file_path, "wb") as buffer:
        buffer.write(contents)
    
    # إعادة تحميل ملفات الطالب فوراً لتظهر في قائمة الملفاته
    sys_agents["rag"].ingest_user_documents(user_id)
    return {"message": "Document uploaded successfully. Your personal knowledge base is updating."}

@router.get("/files")
async def get_user_files(user_id: int = Depends(get_current_user)):
    sources = sys_agents["rag"].get_user_sources(user_id)
    files_list = []
    for src in sources:
        # Determine type and display name
        if src.startswith("youtube:"):
            file_type = "youtube"
            display_name = f"YouTube: {src.split('youtube:')[1]}"
        else:
            file_type = os.path.splitext(src)[1].lower().replace(".", "")
            display_name = os.path.basename(src)
            # إزالة الـ UUID من اسم الملف إذا كان موجوداً (أول 12 حرف + _)
            if "_" in display_name:
                parts = display_name.split("_", 1)
                if len(parts[0]) == 12:  # UUID length used in upload
                    display_name = parts[1]
                    
        files_list.append({
            "source": src,
            "type": file_type,
            "display_name": display_name
        })
    return {"files": files_list}

class DeleteFileRequest(BaseModel):
    source: str

@router.delete("/files")
async def delete_user_file(req: DeleteFileRequest, user_id: int = Depends(get_current_user)):
    success, message = sys_agents["rag"].delete_user_source(user_id, req.source)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"message": message}

from fastapi.responses import FileResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import tempfile

def cleanup_temp_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
            print(f"[PDF] Cleaned up temporary file: {path}")
    except Exception as e:
        print(f"[PDF] Error deleting temp file {path}: {e}")

@router.get("/session/{session_id}/pdf")
async def export_session_pdf(session_id: str, background_tasks: BackgroundTasks, user_id: int = Depends(get_current_user)):
    msgs = db.get_chat_messages(user_id, session_id)
    if not msgs:
        raise HTTPException(status_code=404, detail="No messages found")
        
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    
    # Try to register Arial font on Windows for Arabic characters
    use_font = "Helvetica"
    if sys.platform == "win32":
        font_path = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Fonts", "arial.ttf")
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont("Arial", font_path))
                use_font = "Arial"
            except Exception as e:
                print(f"[PDF] Failed to register Arial font: {e}")
                
    c = canvas.Canvas(path, pagesize=A4)
    
    # Draw Title
    c.setFont(use_font, 12)
    c.drawString(100, 800, f"Chat Export - Session {session_id[:8]}")
    
    y = 770
    c.setFont(use_font, 10)
    for m in msgs:
        role = "Student: " if m["role"] == "user" else "Tutor: "
        raw_text = role + m["content"][:100].replace('\n', ' ') + "..." if len(m["content"]) > 100 else role + m["content"].replace('\n', ' ')
        
        # Reshape and reverse text for RTL if Arabic reshaper works
        try:
            reshaped = arabic_reshaper.reshape(raw_text)
            bidi_text = get_display(reshaped)
        except Exception:
            bidi_text = raw_text
            
        c.drawString(50, y, bidi_text)
        y -= 20
        if y < 50:
            c.showPage()
            y = 800
            c.setFont(use_font, 10)
            
    c.save()
    background_tasks.add_task(cleanup_temp_file, path)
    return FileResponse(path, media_type='application/pdf', filename=f"chat_{session_id[:8]}.pdf")

@router.delete("/session/{session_id}")
async def delete_session(session_id: str, user_id: int = Depends(get_current_user)):
    db.delete_session(user_id, session_id)
    return {"message": "Session deleted successfully"}
