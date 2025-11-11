from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core.config import settings
from app.models.user import User
from app.core.database import SessionLocal
from cryptography.fernet import Fernet
import os
import json

# print(Fernet.generate_key().decode())

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({'exp': expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: int = payload.get("id")
        role: str = payload.get("role")
    except JWTError:
        raise credentials_exception

    db = SessionLocal()
    user = db.query(User).filter(User.id == user_id).first()
    db.close()

    if user is None:
        raise credentials_exception

    return user



ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
fernet = Fernet(ENCRYPTION_KEY.encode())

def encrypt_text(text: str) -> str:
    return fernet.encrypt(text.encode()).decode()

def decrypt_text(enc_text: str) -> str:
    return fernet.decrypt(enc_text.encode()).decode()



def decrypt_config(enc_config):
    """
    Decrypts a datasource config.
    Handles both encrypted strings and already-parsed dicts.
    """
    # If it's already a dictionary, just return it
    if isinstance(enc_config, dict):
        return enc_config

    # If it's a JSON string that looks decrypted, try to parse directly
    if isinstance(enc_config, str):
        try:
            # Some configs may already be plain JSON, not encrypted
            data = json.loads(enc_config)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass  # It's encrypted, continue to decrypt

        # Otherwise, decrypt and then parse JSON
        decrypted_json = decrypt_text(enc_config)
        return json.loads(decrypted_json)

    raise ValueError(f"Invalid config type for decryption: {type(enc_config)}")
