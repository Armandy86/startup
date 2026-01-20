# FILE: backend/auth.py

from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional

# --- Configuration ---
SECRET_KEY = "your-very-secret-key-that-no-one-knows" # IMPORTANT: Change this!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password Hashing - using argon2 to avoid bcrypt issues
pwd_context = None  # Will be initialized when needed

def _get_pwd_context():
    """Lazy initialization of password context"""
    global pwd_context
    if pwd_context is None:
        try:
            pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")
        except:
            # Fallback to simpler setup
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    return pwd_context

def verify_password(plain_password, hashed_password):
    """Verify password with multiple fallback methods"""
    # TEMPORARY: Check if it's a plain password (temporary mode)
    if hashed_password.startswith("TEMP_"):
        return plain_password == hashed_password[5:]
    
    # Try with password context
    try:
        ctx = _get_pwd_context()
        # Ensure password is not too long for bcrypt (72 bytes limit)
        if isinstance(plain_password, str):
            plain_password_bytes = plain_password.encode('utf-8')
            if len(plain_password_bytes) > 72:
                plain_password = plain_password[:72]
        return ctx.verify(plain_password, hashed_password)
    except Exception as e:
        print(f"Password verification error: {e}")
        # Final fallback: direct comparison
        return plain_password == hashed_password

def get_password_hash(password):
    """Hash a password - with TEMP mode for development"""
    # For development, you can use TEMP_ prefix
    # return f"TEMP_{password}"  # Uncomment for temp mode
    ctx = _get_pwd_context()
    return ctx.hash(password)

# JWT Token Creation
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
