from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, make_engine, make_session_factory
from app.routers.financials import router
from app.seed import seed_database
from app.phase2_seed import import_phase2
from app.phase3_seed import import_phase3
from app.routers.business import router as business_router


def create_app(database_url: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = make_engine(database_url)
        Base.metadata.create_all(engine)
        app.state.session_factory = make_session_factory(engine)
        with app.state.session_factory() as session:
            seed_database(session)
            import_phase2(session)
            import_phase3(session)
        yield
        engine.dispose()

    app = FastAPI(title="MSFT Insight API", version="0.3.0", lifespan=lifespan)
    app.include_router(router)
    app.include_router(business_router)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        error = exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail)}
        return JSONResponse(status_code=exc.status_code, content={"data": None, "error": error})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"data": None, "error": {"code": "VALIDATION_ERROR", "message": "Invalid request parameters", "fields": [".".join(map(str, error["loc"])) for error in exc.errors()]}})

    return app


app = create_app()
