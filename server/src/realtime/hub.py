"""Tells connected screens that a queue changed.

Messages carry only a department id. Clients then fetch what they are allowed to
see, so a socket can never leak another patient's details. State lives in this
process: run one worker, or replace the hub with Redis pub/sub to run several.
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Request, WebSocket, WebSocketDisconnect


class Hub:
    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._subscribers: set[asyncio.Queue] = set()

    def bind(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def queue_changed(self, department_id: int) -> None:
        """Called from request threads, after the change is committed."""
        if self._loop is not None:
            self._loop.call_soon_threadsafe(
                self._publish, {"type": "queue_changed", "department_id": department_id}
            )

    def _publish(self, message: dict) -> None:
        for queue in self._subscribers:
            if not queue.full():  # a stalled client falls back to its regular refresh
                queue.put_nowait(message)


def get_hub(request: Request) -> Hub:
    return request.app.state.hub


Realtime = Annotated[Hub, Depends(get_hub)]
router = APIRouter()


@router.websocket("/ws/queues")
async def queue_events(socket: WebSocket):
    hub: Hub = socket.app.state.hub
    await socket.accept()
    queue = hub.subscribe()

    async def send_events():
        try:
            await socket.send_json({"type": "connected"})
            while True:
                await socket.send_json(await queue.get())
        except (WebSocketDisconnect, RuntimeError):
            pass  # the client left mid-send; the receive loop below ends too

    sender = asyncio.create_task(send_events())
    try:
        while True:
            await socket.receive_text()  # nothing is expected; this notices the disconnect
    except WebSocketDisconnect:
        pass
    finally:
        hub.unsubscribe(queue)
        sender.cancel()
