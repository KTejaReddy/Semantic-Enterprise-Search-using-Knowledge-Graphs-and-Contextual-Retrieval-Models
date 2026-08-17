"""User & role administration service."""

from typing import List, Optional

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.security import hash_password
from app.models.user import Permission, Role, User
from app.repositories.user_repo import PermissionRepository, RoleRepository, UserRepository
from app.services.audit_service_proxy import audit


class UserAdminService:
    def list_users(self, db, q: str = "", limit: int = 100) -> List[dict]:
        return [u.to_dict() for u in UserRepository(db).search(q, limit)]

    def create_user(self, db, body) -> dict:
        repo = UserRepository(db)
        if repo.get_by_email(body.email):
            raise ConflictError("Email already registered")
        role = RoleRepository(db).get_by_code(body.role_code)
        if role is None:
            raise ValidationError("Invalid role")
        user = User(
            email=body.email.lower(),
            full_name=body.full_name,
            department=body.department,
            title=body.title,
            role_id=role.id,
        )
        user.set_password(body.password)
        db.add(user)
        db.commit()
        audit(db, None, body.email, "admin.user.create", "user", user.id, {"role": body.role_code})
        return user.to_dict()

    def update_user(self, db, user_id: int, body) -> dict:
        repo = UserRepository(db)
        user = repo.get_or_404(user_id)
        if body.full_name is not None:
            user.full_name = body.full_name
        if body.department is not None:
            user.department = body.department
        if body.title is not None:
            user.title = body.title
        if body.avatar_color is not None:
            user.avatar_color = body.avatar_color
        if body.is_active is not None:
            user.is_active = body.is_active
        if body.role_code:
            role = RoleRepository(db).get_by_code(body.role_code)
            if role is None:
                raise ValidationError("Invalid role")
            user.role_id = role.id
        db.commit()
        audit(db, None, user.email, "admin.user.update", "user", user.id)
        return user.to_dict()

    def delete_user(self, db, user_id: int) -> dict:
        repo = UserRepository(db)
        user = repo.get_or_404(user_id)
        email = user.email
        user.is_active = False  # soft delete keeps audit integrity
        db.commit()
        audit(db, None, email, "admin.user.deactivate", "user", user_id)
        return {"message": "User deactivated"}

    # ------------------------------------------------------------------
    def list_roles(self, db) -> List[dict]:
        return [r.to_dict() for r in RoleRepository(db).list_all()]

    def list_permissions(self, db) -> List[dict]:
        return [p.to_dict() for p in PermissionRepository(db).list_all()]

    def create_role(self, db, body) -> dict:
        role_repo = RoleRepository(db)
        if role_repo.get_by_code(body.code):
            raise ConflictError("Role code already exists")
        role = Role(code=body.code, name=body.name, description=body.description, is_system=False)
        perms = self._resolve_permissions(db, body.permission_codes)
        role.permissions = perms
        db.add(role)
        db.commit()
        audit(db, None, "", "admin.role.create", "role", role.id)
        return role.to_dict()

    def update_role(self, db, role_id: int, body) -> dict:
        role_repo = RoleRepository(db)
        role = role_repo.get_or_404(role_id)
        if role.is_system:
            raise ValidationError("System roles cannot be modified")
        if body.name is not None:
            role.name = body.name
        if body.description is not None:
            role.description = body.description
        if body.permission_codes is not None:
            role.permissions = self._resolve_permissions(db, body.permission_codes)
        db.commit()
        audit(db, None, "", "admin.role.update", "role", role.id)
        return role.to_dict()

    def _resolve_permissions(self, db, codes: List[str]) -> List[Permission]:
        perms = PermissionRepository(db)
        out = []
        for code in codes:
            p = perms.get_by_code(code)
            if p:
                out.append(p)
        return out


user_admin_service = UserAdminService()
