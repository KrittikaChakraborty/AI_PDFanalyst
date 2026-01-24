from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext
import hashlib
from dotenv import load_dotenv
import os

load_dotenv()

SECRET_KEY = os.getenv("secret_key_db")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY_DB not found in .env")
ALGORITHM = "HS256"

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

def _normalize_password(password: str) -> str:
    """
    bcrypt supports max 72 bytes.
    We SHA-256 first to guarantee fixed length.
    """
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def hash_password(password: str) -> str:
    normalized = _normalize_password(password)
    return pwd_context.hash(normalized)

def verify_password(password: str, hashed_password: str) -> bool:
    normalized = _normalize_password(password)
    return pwd_context.verify(normalized, hashed_password)

def create_access_token(data: dict, expires_minutes: int = 60):
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=expires_minutes)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
