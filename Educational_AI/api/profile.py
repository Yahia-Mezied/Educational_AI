from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from core import database as db
from api.deps import get_current_user

router = APIRouter()

@router.get("/", response_model=Dict[str, Any])
async def get_profile(user_id: int = Depends(get_current_user)):
    profile = db.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    quiz_stats = db.get_quiz_stats(user_id)
    
    return {
        "profile": profile,
        "quiz_stats": {
            "total": quiz_stats["total"],
            "correct": quiz_stats["correct"] or 0,
            "wrong": quiz_stats["wrong"] or 0
        }
    }
