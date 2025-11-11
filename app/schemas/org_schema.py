from pydantic import BaseModel
from typing import List, Optional

class OrgCreate(BaseModel):
    name: str


class OrgOut(BaseModel):
    id: int
    name: str
    owner_id: int

    class Config:
        from_attributes = True


class MemberOut(BaseModel):
    id: int                      # changed from user_id -> id to match query
    name: Optional[str] = None
    email: Optional[str] = None
    role: str

    class Config:
        from_attributes = True
from pydantic import BaseModel
from typing import List, Optional

class OrgCreate(BaseModel):
    name: str


class OrgOut(BaseModel):
    id: int
    name: str
    owner_id: int

    class Config:
        from_attributes = True


class MemberOut(BaseModel):
    id: int                      
    name: Optional[str] = None
    email: Optional[str] = None
    role: str

    class Config:
        from_attributes = True
