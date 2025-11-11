from pydantic import BaseModel
from typing import List, Optional

class MemberOut(BaseModel):
    user_id: int
    role: str
    email: Optional[str] = None
    name: Optional[str] = None


    class Config:
        from_attributes = True