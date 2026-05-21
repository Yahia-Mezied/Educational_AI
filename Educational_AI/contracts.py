from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Literal


class StudentProfile(BaseModel):
    student_level: str = "مبتدئ"
    mastered_topics: List[str] = []
    struggling_topics: Dict[str, int] = {}  # الموضوع → عدد المحاولات
    current_topic: Optional[str] = None
    score: int = 0  # نقاط الطالب
    streak_count: int = 0  # عدد الإجابات الصحيحة المتتالية


class UserQuery(BaseModel):
    query_text: str
    language: str = "ar"


class RouteDecision(BaseModel):
    model_config = {"extra": "forbid"}

    selected_agent: str = Field(description="One of: 'rag_path', 'search_path', 'general_chat', 'out_of_domain', 'malicious'")
    optimized_keyword: str = Field(description="The technical keyword in English")


class FinalResponse(BaseModel):
    model_config = {"extra": "forbid"}

    answer: str
    current_topic: Optional[str] = Field(None, description="The main AI/Tech topic discussed in this response, in English")
    quiz_active: bool = Field(False, description="True if you just asked the student a quiz question")
    quiz_result: Optional[bool] = Field(None, description="True = student passed quiz, False = student failed quiz, None = not a quiz evaluation")
    quiz_difficulty: Optional[Literal["easy", "medium", "hard"]] = Field(None, description="Difficulty of the quiz: 'easy', 'medium', or 'hard'")