"""Role-permission mapping model.

One row = one (role, permission) grant.  ``admin`` does not need rows: the
permission service treats it as owning every permission (hard safety net).
"""

from sqlalchemy import Column, String, Index

from backend.app.db.session import Base


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role = Column(String(50), nullable=False, primary_key=True)
    permission = Column(String(64), nullable=False, primary_key=True)

    __table_args__ = (Index("ix_role_permissions_role", "role"),)
