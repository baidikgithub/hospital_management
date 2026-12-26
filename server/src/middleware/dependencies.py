"""FastAPI dependencies: database sessions, the signed-in user, role checks."""

from typing import Annotated, Iterator

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..modules.users import service as users
from ..modules.users.models import Role, User
from ..shared.errors import Forbidden, Unauthorized

bearer = HTTPBearer(auto_error=False, description="Token returned by POST /api/auth/login")


def get_read_db(request: Request) -> Iterator[Session]:
    with request.app.state.db.read_session() as session:
        yield session


def get_write_db(request: Request) -> Iterator[Session]:
    """Routes commit explicitly; anything uncommitted is rolled back on close."""
    with request.app.state.db.write_session() as session:
        yield session


ReadDb = Annotated[Session, Depends(get_read_db)]
WriteDb = Annotated[Session, Depends(get_write_db)]


def bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    if credentials is None:
        raise Unauthorized("not_signed_in", "Sign in to continue.")
    return credentials.credentials


BearerToken = Annotated[str, Depends(bearer_token)]


def current_user(request: Request, token: BearerToken) -> User:
    # Uses its own short session so it never holds a transaction during the request.
    with request.app.state.db.read_session() as session:
        return users.user_for_session(session, token)


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != Role.ADMIN:
        raise Forbidden("admin_only", "Only administrators can do this.")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def queue_operator(department_id: int, user: CurrentUser) -> User:
    """Staff tied to a department may only run that department's queue."""
    if user.role != Role.ADMIN and user.department_id not in (None, department_id):
        raise Forbidden("wrong_department", "You are not assigned to this department.")
    return user


QueueOperator = Annotated[User, Depends(queue_operator)]
