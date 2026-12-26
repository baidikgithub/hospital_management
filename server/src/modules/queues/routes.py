from enum import StrEnum

from fastapi import APIRouter

from ...middleware.dependencies import QueueOperator, ReadDb, WriteDb
from ...realtime.hub import Realtime
from ..tokens import service as tokens
from . import service
from .schemas import CallNextIn, QueueOut, StaffQueueOut, StaffToken

router = APIRouter(prefix="/queues", tags=["Queues"])


class Action(StrEnum):
    RECALL = "recall"
    START = "start"
    COMPLETE = "complete"
    NO_SHOW = "no-show"
    REJOIN = "rejoin"
    CANCEL = "cancel"


ACTIONS = {
    Action.RECALL: tokens.recall,
    Action.START: tokens.start,
    Action.COMPLETE: tokens.complete,
    Action.NO_SHOW: tokens.mark_no_show,
    Action.REJOIN: tokens.rejoin,
    Action.CANCEL: tokens.cancel,
}


@router.get("", response_model=list[QueueOut], summary="Live status of every open department")
def all_queues(db: ReadDb):
    """Public. Contains token numbers only, never names or phone numbers."""
    return service.all_public_queues(db)


@router.get("/{department_id}/staff", response_model=StaffQueueOut, summary="Full queue (staff)")
def staff_queue(department_id: int, _user: QueueOperator, db: ReadDb):
    return service.staff_queue(db, department_id)


@router.post("/{department_id}/call-next", response_model=StaffToken, summary="Call the next token (staff)")
def call_next(department_id: int, body: CallNextIn, _user: QueueOperator, db: WriteDb, hub: Realtime):
    """409 `counter_busy` while this counter still has a patient, `queue_empty` when nobody waits."""
    token = tokens.call_next(db, department_id, body.counter)
    db.commit()
    hub.queue_changed(department_id)
    return service.staff_token(token)


@router.post(
    "/{department_id}/tokens/{token_id}/{action}",
    response_model=StaffToken,
    summary="Move a token along (staff)",
)
def token_action(
    department_id: int, token_id: int, action: Action, _user: QueueOperator, db: WriteDb, hub: Realtime
):
    """
    | Action | From | To |
    |---|---|---|
    | `recall` | called | called (announced again) |
    | `start` | called | serving |
    | `complete` | serving | completed |
    | `no-show` | called | no_show |
    | `rejoin` | no_show | waiting, at the end of the queue |
    | `cancel` | waiting, no_show | cancelled |

    Any other starting state gives 409 `invalid_transition`.
    """
    token = ACTIONS[action](db, tokens.get_in_department_for_update(db, department_id, token_id))
    db.commit()
    hub.queue_changed(department_id)
    return service.staff_token(token)
