import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, SQLAlchemyError

from app.api.routes import (
    auth,
    books,
    circulation,
    contests,
    feed,
    fines,
    librarians,
    me,
    newspapers,
    reports,
    requests,
    users,
)
from app.core.exceptions import AppError
from app.core.sessions import ensure_session_table
from app.services.reminders import reminder_loop
from app.services.registration import router as registration_router, ensure_registration_table

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_session_table()
    ensure_registration_table()
    task = asyncio.create_task(reminder_loop())
    yield
    task.cancel()


def create_app() -> FastAPI:
    app = FastAPI(title="AutoStack Library API", version="3.0.0", lifespan=lifespan)

    @app.exception_handler(DataError)
    async def bad_data(_, __):
        return JSONResponse(status_code=400, content={"detail": "A value is too long or invalid."})

    modules = (auth, me, books, users, librarians, circulation, fines, reports)
    modules += (requests, newspapers, contests, feed)
    app.include_router(registration_router, prefix="/api")
    for module in modules:
        app.include_router(module.router, prefix="/api")

    @app.exception_handler(AppError)
    def handle_app_error(_: Request, error: AppError) -> JSONResponse:
        return JSONResponse({"detail": error.message}, status_code=error.status_code)

    @app.exception_handler(SQLAlchemyError)
    def handle_db_error(_: Request, error: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error", exc_info=error)
        return JSONResponse({"detail": "A database error occurred."}, status_code=500)

    return app


app = create_app()
