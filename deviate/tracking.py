"""Counting and introduction requests: the proof we show a provider before asking them to pay.

Two tables in Supabase, written only by this server with the secret key (see tracking.sql):
- site_events: nameless counts. A visit, a plan, a step, a provider shown or clicked.
- intro_requests: a founder asking us to introduce them to one provider, with their consent.

Without SUPABASE_SECRET_KEY the site runs as normal, counts nothing and hides the button.
Counting must never break or slow a page, so every failure here is logged and swallowed,
except a failed introduction request, which the founder needs to know about.
"""

from __future__ import annotations

import logging
import os
import time
from collections import defaultdict, deque
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

log = logging.getLogger("deviate")
router = APIRouter(prefix="/api")

SLUG = r"^[a-z0-9-]*$"
Source = Literal["", "plan", "listed", "search"]
EVENT_LIMIT, INTRO_LIMIT, WINDOW = 300, 5, 3600  # per visitor per hour
_event_hits: dict[str, deque] = defaultdict(deque)
_intro_hits: dict[str, deque] = defaultdict(deque)


def enabled() -> bool:
    return bool(os.getenv("SUPABASE_URL", "").strip() and os.getenv("SUPABASE_SECRET_KEY", "").strip())


@lru_cache(maxsize=2)
def _client(url: str, key: str):
    from supabase import create_client

    return create_client(url, key)


def _insert(table: str, rows: list[dict]) -> None:
    """The one place that touches the database. Tests replace it."""
    _client(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()).table(table).insert(rows).execute()


def _allowed(hits: dict[str, deque], request: Request, most: int) -> bool:
    visitor = request.headers.get("x-forwarded-for") if os.getenv("VERCEL") else None
    mine = hits[visitor or (request.client.host if request.client else "unknown")]
    now = time.time()
    while mine and mine[0] < now - WINDOW:
        mine.popleft()
    if len(mine) >= most:
        return False
    mine.append(now)
    return True


def record(kind: str, rows: list[dict] | None = None, **fields) -> None:
    """Count one thing, or one thing per row. Never raises."""
    if not enabled():
        return
    try:
        _insert("site_events", [{"kind": kind, **fields, **row} for row in (rows or [{}])])
    except Exception as exc:
        log.warning("event could not be counted: %s", type(exc).__name__)


class Context(BaseModel):
    """Where the founder was. Nothing here identifies a person."""

    visitor: str = Field(default="", max_length=40, pattern=SLUG)
    business: str = Field(default="", max_length=20, pattern=SLUG)
    place: str = Field(default="", max_length=20, pattern=SLUG)
    area: str = Field(default="", max_length=60)
    step_id: str = Field(default="", max_length=40, pattern=SLUG)
    provider: str = Field(default="", max_length=200)
    provider_url: str = Field(default="", max_length=500)
    source: Source = ""
    sponsored: bool = False


class Event(Context):
    kind: Literal["visit", "plan", "step", "click"]


class Intro(Context):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str = Field(default="", max_length=40)
    note: str = Field(default="", max_length=600)
    consent: Literal[True]
    provider: str = Field(min_length=1, max_length=200)
    website: str = Field(default="", max_length=200)  # Hidden on the page. Only a robot fills it in.


@router.post("/event")
def event(body: Event, request: Request) -> dict:
    if _allowed(_event_hits, request, EVENT_LIMIT):
        record(**body.model_dump())
    return {"ok": True}


@router.post("/intro")
def intro(body: Intro, request: Request) -> dict:
    """Save a founder's request to be introduced to one provider."""
    if not enabled():
        raise HTTPException(503, "Introductions are not set up on this site yet.")
    if body.website:
        return {"ok": True}
    if not _allowed(_intro_hits, request, INTRO_LIMIT):
        raise HTTPException(429, "You have reached the hourly limit for introduction requests. Try again later.")
    row = body.model_dump(exclude={"website"})
    row = {k: v.strip() if isinstance(v, str) else v for k, v in row.items()}
    try:
        _insert("intro_requests", [row])
    except Exception as exc:
        log.warning("introduction request could not be saved: %s", type(exc).__name__)
        raise HTTPException(502, "We could not save your request. Try again in a minute.")
    return {"ok": True}
