from fastapi import Depends, HTTPException, status

from app import models
from app.auth import get_current_active_user


class RoleChecker:
    # Dependency class to check user roles.
    # Usage: Depends(RoleChecker(["admin", "mess_secretary"]))
    def __init__(self, allowed_roles: list):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: models.User = Depends(get_current_active_user)):
        if current_user.role.value not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"User with role '{current_user.role.value}' "
                    "is not authorized to access this resource"
                ),
            )
        return current_user
