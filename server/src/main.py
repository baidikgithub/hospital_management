"""Application entry point: uvicorn src.main:app"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config.database import Database
from .config.settings import settings
from .middleware.errors import install_error_handlers
from .modules.departments.routes import router as departments
from .modules.queues.routes import router as queues
from .modules.reports.routes import router as reports
from .modules.tokens.routes import router as tokens
from .modules.users.routes import auth_router, router as users
from .realtime.hub import Hub, router as realtime
from .shared.errors import NotFound


def create_app(database_url: str = settings.database_url) -> FastAPI:
    database = Database(database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        database.create_tables()
        app.state.hub.bind(asyncio.get_running_loop())
        yield
        database.engine.dispose()

    app = FastAPI(
        title="OPD Queue API",
        version="1.0.0",
        description=(
            "Tokens, live queues and footfall reports for a hospital outpatient department.\n\n"
            "Errors always look like `{\"error\": {\"code\", \"message\"}}`. "
            "Live updates: connect to the WebSocket `/ws/queues` and refetch when it sends "
            "`{\"type\": \"queue_changed\", \"department_id\": 1}`."
        ),
        lifespan=lifespan,
    )
    app.state.db = database
    app.state.hub = Hub()
    install_error_handlers(app)
    if settings.client_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.client_origins,
            allow_methods=["GET", "POST", "PATCH"],
            allow_headers=["Authorization", "Content-Type"],
        )

    api = APIRouter(prefix="/api")
    for router in (auth_router, tokens, queues, departments, reports, users):
        api.include_router(router)

    @api.get("/health", tags=["Health"], summary="Is the server up?")
    def health():
        return {"status": "ok"}

    app.include_router(api)
    app.include_router(realtime)

    # After `npm run build`, this one process serves the client too.
    index = settings.client_dist / "index.html"
    if index.exists():
        app.mount("/assets", StaticFiles(directory=settings.client_dist / "assets"))

        @app.get("/{path:path}", include_in_schema=False)
        def client(path: str):
            if path.startswith("api/"):
                raise NotFound("not_found", "No such endpoint.")
            return FileResponse(index)

    else:

        @app.get("/", include_in_schema=False)
        def root():
            return {"status": "ok", "message": "OPD Queue API. See /docs."}

    return app


app = create_app()
