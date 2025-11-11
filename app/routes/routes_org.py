from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db, SessionLocal
from app.schemas.org_schema import OrgCreate, OrgOut, MemberOut
from app.models.organization import Organization
from app.models.membership import Membership
from app.models.user import User
from app.routes.deps import get_current_user

router = APIRouter(prefix="/api/org", tags=["Organizations"])

# ✅ Optional: re-use global get_db instead of redefining
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ✅ Reusable decorator for role restriction
def require_roles(*roles):
    def decorator(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(
                status_code=403, detail="Not enough permissions to access this resource."
            )
        return user
    return Depends(decorator)


# ✅ CREATE ORGANIZATION
@router.post("/create", response_model=OrgOut)
def create_org(
    payload: OrgCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ):
    # Check if org name already exists
    existing = db.query(Organization).filter_by(name=payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Organization already exists.")

    try:
        org = Organization(name=payload.name, owner_id=current_user.id)
        db.add(org)
        db.commit()
        db.refresh(org)

        membership = Membership(user_id=current_user.id, org_id=org.id, role="Admin")
        db.add(membership)

        # ✅ Fix here — no db.add(current_user)
        current_user.org_id = org.id
        current_user.role = "Admin"
        db.merge(current_user)  # safe session merge

        db.commit()
        return org

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error creating org: {e}")

# ✅ GET ORG MEMBERS (clean + serializable)
@router.get("/members", response_model=list[MemberOut])
def get_org_members(
    db: Session = Depends(get_db),
    current_user: User = require_roles("Admin", "Analyst", "Viewer"),
):
    if not current_user.org_id:
        raise HTTPException(status_code=400, detail="User not part of any organization.")

    if current_user.role in ["Admin", "Analyst"]:
        members = (
            db.query(User.id, User.name, Membership.role)
            .join(Membership, User.id == Membership.user_id)
            .filter(Membership.org_id == current_user.org_id)
            .all()
        )

        # ✅ Convert SQLAlchemy Row objects → dicts
        return [
            {"id": m.id, "name": m.name, "role": m.role}
            for m in members
        ]

    elif current_user.role == "Viewer":
        return [
            {"id": current_user.id, "name": current_user.name, "role": current_user.role}
        ]

    else:
        raise HTTPException(status_code=403, detail="Invalid role access.")
