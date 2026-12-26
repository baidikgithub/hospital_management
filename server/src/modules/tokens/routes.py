from fastapi import APIRouter, Response
from sqlalchemy.orm import Session

from ...middleware.dependencies import ReadDb, WriteDb
from ...realtime.hub import Realtime
from ...shared import clock
from ..queues.service import place_in_queue
from . import service
from .models import Token
from .schemas import RegisterIn, RegisterOut, TokenOut

router = APIRouter(prefix="/tokens", tags=["Tokens (patients)"])


def token_out(db: Session, token: Token) -> TokenOut:
    people_ahead, wait = place_in_queue(db, token)
    return TokenOut(
        access_code=token.access_code,
        label=token.label,
        department_id=token.department_id,
        department_name=token.department.name,
        service_date=token.service_date,
        status=token.status,
        expired=token.service_date != clock.today(),
        counter=token.counter,
        call_count=token.call_count,
        created_at=token.created_at,
        called_at=token.called_at,
        people_ahead=people_ahead,
        estimated_wait_minutes=wait,
    )


@router.post(
    "",
    response_model=RegisterOut,
    status_code=201,
    summary="Register and get a token",
    responses={200: {"model": RegisterOut, "description": "The patient already had a token here today"}},
)
def register(body: RegisterIn, response: Response, db: WriteDb, hub: Realtime):
    """Safe to repeat: the same name and phone never gets a second open token for one department."""
    outcome, token = service.register(db, body)
    result = token_out(db, token)
    db.commit()
    if outcome != "existing":
        hub.queue_changed(token.department_id)
    if outcome != "created":
        response.status_code = 200
    return {"outcome": outcome, "token": result}


@router.get("/{access_code}", response_model=TokenOut, summary="Live status of one token")
def status(access_code: str, db: ReadDb):
    return token_out(db, service.get_by_code(db, access_code))


@router.post("/{access_code}/rejoin", response_model=TokenOut, summary="Rejoin after missing a call")
def rejoin(access_code: str, db: WriteDb, hub: Realtime):
    """Keeps the same number and goes to the end of the queue."""
    return _change(service.rejoin, access_code, db, hub)


@router.post("/{access_code}/cancel", response_model=TokenOut, summary="Leave the queue")
def cancel(access_code: str, db: WriteDb, hub: Realtime):
    return _change(service.cancel, access_code, db, hub)


def _change(action, access_code: str, db: Session, hub) -> TokenOut:
    token = action(db, service.get_by_code_for_update(db, access_code))
    result = token_out(db, token)
    db.commit()
    hub.queue_changed(token.department_id)
    return result
