import logging
import os
import subprocess
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import db, llm, rules, service
from app.extract import read_bill
from app.models import Claim, Decision

app = FastAPI(title="Expense Claim Checker", version="0.1.0")
POLICY = rules.load_policy()
log = logging.getLogger("uvicorn.error")


def _commit_sha() -> str:
    if os.getenv("GIT_SHA"):
        return os.environ["GIT_SHA"]
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class BillText(BaseModel):
    text: str = Field(min_length=1, max_length=20_000, pattern=r"\S")


@app.get("/", include_in_schema=False)
def web_form():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    model = os.getenv("MODEL_VERSION", "rules-v1")
    if llm.model_name():
        model += f"+{llm.model_name()}"
    return {"commit": _commit_sha(), "model": model}


@app.post("/extract")
def extract(payload: BillText):
    return read_bill(payload.text)


@app.post("/claims/decide", response_model=Decision)
def decide(claim: Claim):
    try:
        with db.connect() as conn:
            return service.decide_claim(conn, claim, POLICY)
    except psycopg.DataError as exc:  # e.g. NUL byte in a string
        raise HTTPException(422, "Claim contains a value the database cannot store.") from exc
    except psycopg.Error as exc:
        log.exception("database error")
        raise HTTPException(503, "Database unavailable; claim was not saved.") from exc
