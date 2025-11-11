from sqlalchemy import Column, Integer, ForeignKey, String, UniqueConstraint
from app.core.database import Base

class Membership(Base):
    __tablename__ = "memberships"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    role = Column(String, default="Viewer")  # per-org role
    __table_args__ = (UniqueConstraint("user_id", "org_id", name="_user_org_uc"),)
