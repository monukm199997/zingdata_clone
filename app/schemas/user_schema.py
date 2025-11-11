from pydantic import BaseModel, EmailStr
from typing import Optional

class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: Optional[str]
    role: str
    org_id: Optional[int]

    class Config:
        from_attributes = True
