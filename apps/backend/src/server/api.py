from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI

from server.database import get_db

app = FastAPI(title="Team C API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db(connection: Annotated[psycopg.Connection, Depends(get_db)]) -> dict[str, str]:
    connection.execute("SELECT 1").fetchone()
    return {"database": "ok"}
