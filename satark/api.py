"""Local web server. Message text is never saved, logged or sent anywhere."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .checker import Checker
from .guard import Card
from .rules import guide

WEB = Path(__file__).resolve().parents[1] / "web"
MAX_CHARS = 5000

app = FastAPI(title="Satark Scam Shield", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


def optional_llm():
    """Off by default: in our test the small LLM explained worse than the templates (RESULTS.md)."""
    if os.environ.get("SATARK_LLM") != "1":
        return None
    from .llm import LLM
    return LLM()


checker = Checker(optional_llm())
GUIDE = guide()


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHARS)

    @field_validator("text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("blank")
        return v


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, exc: RequestValidationError):
    # The default error repeats the message text back. Ours does not.
    return JSONResponse({"error": f"Send a text of 1 to {MAX_CHARS} characters."}, status_code=422)


@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    r.headers["Cache-Control"] = "no-store"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


@app.post("/check")
def check(m: Message) -> Card:
    return checker.check(m.text)


@app.get("/flags")
def flags() -> list[dict]:
    return GUIDE


app.mount("/", StaticFiles(directory=WEB, html=True))
