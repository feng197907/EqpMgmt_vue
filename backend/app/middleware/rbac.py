"""RBAC middleware — menu-level permission enforcement for API routes.

Enforcement model (progressive RBAC, 方案 C):
1. Public paths (login / docs / health / js-error) are always allowed.
2. ``admin`` always passes — it owns every permission (hard safety net).
3. For a path mapped to a menu permission in ``ROUTE_PERMISSION_MAP``, the
   required permission key is looked up against the role's grants stored in
   ``role_permissions``.  Missing permission → 403.
4. Paths without a dynamic mapping fall back to the legacy static
   ``ROUTE_ROLE_MAP`` (e.g. ``/api/v1/device-changes``) so behaviour is fully
   backward compatible.
5. Any failure resolving permissions (e.g. table missing on an old database
   that has not been seeded yet) falls back to the code-defined defaults and
   then to the static role map — never locks anyone out by accident.
"""

import logging
from typing import FrozenSet, Optional, Set

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.app.core.security import decode_token
from backend.app.core.permissions import (
    ROUTE_PERMISSION_MAP,
    default_permissions_for_role,
    permission_for_path,
)

logger = logging.getLogger("rbac_middleware")


PUBLIC_PATHS: FrozenSet[str] = frozenset(
    {
        "/",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/log/js-error",
        "/api/v1/password/request-reset",
    }
)

PUBLIC_PREFIXES: FrozenSet[str] = frozenset(
    {
        "/static/",
        # 设备二维码扫码后的免登录展示接口（仅铭牌非敏感字段）
        "/api/v1/public/",
    }
)

# Static role fallback for paths that have no dynamic permission mapping.
# Kept identical to the pre-RBAC version to guarantee backward compatibility.
ROUTE_ROLE_MAP = {
    "/api/v1/device-changes": {"admin", "equipment_engineer", "qa_manager"},
}


def _static_required_roles(path: str) -> Optional[Set[str]]:
    for prefix, roles in ROUTE_ROLE_MAP.items():
        if path.startswith(prefix):
            return roles
    return None


class RBACMiddleware(BaseHTTPMiddleware):
    """Starlette middleware enforcing menu-level RBAC on API routes."""

    def __init__(
        self,
        app,
        public_paths: Optional[FrozenSet[str]] = None,
        public_prefixes: Optional[FrozenSet[str]] = None,
    ) -> None:
        super().__init__(app)
        self.public_paths = public_paths or PUBLIC_PATHS
        self.public_prefixes = public_prefixes or PUBLIC_PREFIXES

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        if request.method == "OPTIONS":
            return await call_next(request)
        if self._is_public(path):
            return await call_next(request)
        if not path.startswith("/api/"):
            return await call_next(request)

        auth_header = request.headers.get("authorization", "")
        if not auth_header.lower().startswith("bearer "):
            return JSONResponse(status_code=401, content={"detail": "未登录或登录已失效"})

        try:
            payload = decode_token(auth_header.split(" ", 1)[1])
        except Exception:
            return JSONResponse(status_code=401, content={"detail": "令牌无效或已过期"})

        role = payload.get("role")

        # admin is the hard safety net: always allowed, never locked out.
        if role == "admin":
            return await call_next(request)

        # ── Dynamic permission check (menu-level) ──────────────────────────
        required_perm = permission_for_path(path)
        if required_perm is not None:
            granted = self._resolve_permissions(role)
            if required_perm not in granted:
                logger.warning(
                    "RBAC denied: user_id=%s role=%s path=%s perm=%s",
                    payload.get("sub"), role, path, required_perm,
                )
                return JSONResponse(
                    status_code=403,
                    content={"detail": f"没有权限访问：{required_perm}"},
                )
            return await call_next(request)

        # ── Static role fallback (non-menu legacy paths) ───────────────────
        required_roles = _static_required_roles(path)
        if required_roles is not None and role not in required_roles:
            logger.warning(
                "RBAC denied (static): user_id=%s role=%s path=%s required=%s",
                payload.get("sub"), role, path, required_roles,
            )
            return JSONResponse(status_code=403, content={"detail": "没有访问权限"})

        return await call_next(request)

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve_permissions(role: str) -> Set[str]:
        """Load a role's granted permissions.

        Falls back to code defaults if the DB is unavailable or not seeded —
        this keeps old deployments and the test suite working without a
        migration step, while the API layer still enforces fine-grained rules.
        """
        try:
            from backend.app.db.session import SessionLocal
            from backend.app.services.permission_service import get_permissions_for_role

            with SessionLocal() as db:
                return set(get_permissions_for_role(db, role))
        except Exception as exc:  # pragma: no cover - defensive only
            logger.debug("Permission lookup failed for role=%s: %s", role, exc)
            return set(default_permissions_for_role(role))

    def _is_public(self, path: str) -> bool:
        if path in self.public_paths:
            return True
        return any(path.startswith(p) for p in self.public_prefixes)
