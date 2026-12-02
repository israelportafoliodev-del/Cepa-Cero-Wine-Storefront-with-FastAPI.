"""Wine catalog and demonstration orders."""
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
CATALOG = {
    1: {"id": 1, "name": "Errázuriz", "price_cents": 1800, "image": "vino4.jpg"},
    2: {"id": 2, "name": "Penfolds", "price_cents": 2500, "image": "vino3.jpg"},
    3: {"id": 3, "name": "M. Chapoutier", "price_cents": 2200, "image": "vino5.jpg"},
}


class OrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    wine_id: Annotated[int, Field(strict=True, gt=0)]
    quantity: Annotated[int, Field(strict=True, ge=1, le=12)]


class Order(BaseModel):
    request_id: UUID
    wine_id: int
    quantity: int
    total_cents: int
    currency: str


class Wine(BaseModel):
    id: int
    name: str
    price_cents: int
    image: str


def create_app(database: Path | None = None) -> FastAPI:
    database = database or Path(os.environ.get("WINE_DB_PATH", ROOT / "data" / "orders.sqlite3"))

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    request_id TEXT PRIMARY KEY NOT NULL,
                    wine_id INTEGER NOT NULL CHECK (wine_id > 0),
                    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 12),
                    total_cents INTEGER NOT NULL CHECK (total_cents > 0)
                )
            """)
        yield

    app = FastAPI(title="El Buen Vino", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

    @app.middleware("http")
    async def response_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(ROOT / "static" / "index.html")

    @app.get("/api/wines", response_model=list[Wine])
    def wines():
        return list(CATALOG.values())

    @app.post("/api/orders", response_model=Order, status_code=201, responses={
        200: {"model": Order, "description": "Existing order for the same request"},
        404: {"description": "Wine missing from the catalog"},
        409: {"description": "Request ID already used for different order details"},
    })
    def place_order(payload: OrderInput, response: Response):
        request_id = str(payload.request_id)
        wine = CATALOG.get(payload.wine_id)
        if wine is None:
            raise HTTPException(404, "Wine not found")

        with closing(sqlite3.connect(database)) as connection, connection:
            result = connection.execute(
                """
                INSERT INTO orders (request_id, wine_id, quantity, total_cents)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (request_id) DO NOTHING
                """,
                (request_id, payload.wine_id, payload.quantity, wine["price_cents"] * payload.quantity),
            )
            wine_id, quantity, total_cents = connection.execute(
                "SELECT wine_id, quantity, total_cents FROM orders WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if (wine_id, quantity) != (payload.wine_id, payload.quantity):
                raise HTTPException(409, "Request ID already used")
            if result.rowcount == 0:
                response.status_code = 200

        return Order(
            request_id=payload.request_id, wine_id=wine_id, quantity=quantity,
            total_cents=total_cents, currency="USD",
        )

    return app


app = create_app()
