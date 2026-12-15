import logging
import os
import subprocess

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import db, rules, service
from app.extract import extract_fields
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


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return {"commit": _commit_sha(), "model": os.getenv("MODEL_VERSION", "rules-v1")}


@app.post("/extract")
def extract(payload: BillText):
    return extract_fields(payload.text)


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
