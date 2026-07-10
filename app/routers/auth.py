from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
from supabase import create_client
from dotenv import load_dotenv
import os

load_dotenv()

router = APIRouter(prefix="/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 1440))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

class LoginRequest(BaseModel):
    username: str
    password: str
    role: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    name: str

def create_token(data: dict):
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    data.update({"exp": expire})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def verify_password(plain, hashed):
    import bcrypt as bcrypt_lib
    return bcrypt_lib.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))

@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest):
    try:
        result = supabase.table("users").select("*").eq("role", data.role).execute()
        users = result.data

        matched = None
        for u in users:
            if (
                u.get("email")       == data.username or
                u.get("phone")       == data.username or
                u.get("employee_id") == data.username or
                u.get("admission_no")== data.username
            ):
                matched = u
                break

        if not matched:
            raise HTTPException(status_code=401, detail="Incorrect credentials")

        import bcrypt as bcrypt_lib
        if not bcrypt_lib.checkpw(data.password.encode('utf-8'), matched["password_hash"].encode('utf-8')):
            raise HTTPException(status_code=401, detail="Incorrect credentials")

        token = create_token({"sub": str(matched["id"]), "role": data.role})
        return {
            "access_token": token,
            "token_type":   "bearer",
            "role":         data.role,
            "name":         matched["name"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    