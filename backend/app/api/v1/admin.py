from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin, require_editor
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.discount import DashboardStats
from app.services.stats import get_dashboard_stats

router = APIRouter()


@router.get("/admin/stats", response_model=DashboardStats)
def admin_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DashboardStats:
    return get_dashboard_stats(db)


@router.get("/admin/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[User]:
    return db.query(User).order_by(User.id).all()
