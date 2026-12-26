from fastapi import APIRouter

from ...middleware.dependencies import AdminUser, BearerToken, CurrentUser, ReadDb, WriteDb
from . import service
from .schemas import LoginIn, LoginOut, UserCreate, UserOut, UserUpdate

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
router = APIRouter(prefix="/users", tags=["Users (admin)"])


@auth_router.post("/login", response_model=LoginOut, summary="Sign in")
def login(body: LoginIn, db: WriteDb):
    token, expires_at, user = service.login(db, body.username, body.password)
    db.commit()
    return {"access_token": token, "expires_at": expires_at, "user": user}


@auth_router.post("/logout", status_code=204, summary="Sign out")
def logout(token: BearerToken, db: WriteDb):
    service.logout(db, token)
    db.commit()


@auth_router.get("/me", response_model=UserOut, summary="The signed-in account")
def me(user: CurrentUser):
    return user


@router.get("", response_model=list[UserOut], summary="List accounts")
def list_users(_admin: AdminUser, db: ReadDb):
    return service.list_users(db)


@router.post("", response_model=UserOut, status_code=201, summary="Create an account")
def create_user(body: UserCreate, _admin: AdminUser, db: WriteDb):
    user = service.create_user(db, body)
    db.commit()
    return user


@router.patch("/{user_id}", response_model=UserOut, summary="Change an account")
def update_user(user_id: int, body: UserUpdate, admin: AdminUser, db: WriteDb):
    user = service.update_user(db, user_id, body, admin.id)
    db.commit()
    return user
