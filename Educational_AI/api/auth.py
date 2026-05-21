from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from core import auth
from core import database as db
from api.deps import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import timedelta

router = APIRouter()

class SignupRequest(BaseModel):
    name: str
    academic_id: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    user_name: str
    academic_id: str

@router.post("/signup", response_model=Token)
async def signup(req: SignupRequest):
    success, message, user_id_val = auth.signup(req.name, req.academic_id, req.password)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    
    # After successful signup, fetch user to generate token
    user = db.get_user_by_academic_id(req.academic_id)
    if not user:
        raise HTTPException(status_code=500, detail="User created but could not be retrieved")
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user["id"])}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user["id"],
        "user_name": user["name"],
        "academic_id": user["academic_id"]
    }

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # OAuth2PasswordRequestForm expects username and password fields
    # We will map 'username' to 'academic_id'
    success, message, user_data = auth.login(form_data.username, form_data.password)
    if not success:
        raise HTTPException(status_code=401, detail=message)
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user_data["id"])}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user_data["id"],
        "user_name": user_data["name"],
        "academic_id": user_data["academic_id"]
    }
