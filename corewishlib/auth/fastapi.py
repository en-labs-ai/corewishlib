"""
FastAPI authorization helpers for authenticated and role-based route protection.
"""

from typing import Any, Callable, Iterable, Optional


def require_roles(current_user_dependency: Callable, roles: Optional[Iterable[str]] = None):
    """
    Build a FastAPI dependency that ensures the current user is authenticated and optionally has any of the given roles.
    """
    try:
        from fastapi import Depends, HTTPException, status
    except ImportError as exc:
        raise ImportError("fastapi is not installed. Install with: pip install corewishlib[fastapi]") from exc

    expected_roles = [role for role in (roles or []) if role]

    async def dependency(current_user=Depends(current_user_dependency)):
        if not expected_roles:
            return current_user

        user_roles = getattr(current_user, "roles", None)
        if user_roles is None and isinstance(current_user, dict):
            user_roles = current_user.get("roles", [])
        user_roles = list(user_roles or [])

        if not any(role in user_roles for role in expected_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return current_user

    return dependency


def authorize(current_user_dependency: Callable, roles: Optional[Iterable[str]] = None):
    """
    Return a `Depends(...)` object that can be used in route dependencies for authentication/authorization.
    """
    try:
        from fastapi import Depends
    except ImportError as exc:
        raise ImportError("fastapi is not installed. Install with: pip install corewishlib[fastapi]") from exc

    return Depends(require_roles(current_user_dependency, roles=roles))


def authorized_route(
    route_factory: Callable[..., Callable],
    *route_args: Any,
    current_user_dependency: Callable,
    roles: Optional[Iterable[str]] = None,
    dependencies: Optional[Iterable[Any]] = None,
    **route_kwargs: Any,
):
    """
    Wrap a FastAPI route decorator and append an authorization dependency.

    Example:
        @authorized_route(
            router.get,
            "/admin",
            current_user_dependency=get_current_user,
            roles=["admin"],
        )
        async def admin_only():
            return {"ok": True}
    """
    merged_dependencies = list(route_kwargs.pop("dependencies", []))
    if dependencies:
        merged_dependencies.extend(list(dependencies))
    merged_dependencies.append(authorize(current_user_dependency, roles=roles))
    return route_factory(*route_args, dependencies=merged_dependencies, **route_kwargs)
