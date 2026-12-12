"""Optional accounts for the website, on top of auth.py and profiles.py.

Sign-in tokens live in HttpOnly cookies, so page scripts can't read them. Without Supabase
settings in .env, the site runs as normal and hides its account buttons.
"""

from __future__ import annotations

import logging
import os
import time
from collections import defaultdict, deque

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

import auth
import profiles

log = logging.getLogger("deviate")
router = APIRouter(prefix="/api")
HOUR = 3600  # Supabase access tokens last an hour by default. After that, people sign in again.
FOOD_TYPE = {
    "restaurant": "restaurant or cafe",
    "truck": "food truck",
    "caterer": "caterer",
    "bakery": "bakery",
    "cottage": "home-based cottage food",
    "packaged": "packaged food maker",
}
# Our plan steps, matched to the steps providers are listed under.
PROVIDER_STEP = {
    "advisor": "funding",
    "legal": "legal",
    "insurance": "insurance",
    "budget": "accounting",
    "funding": "funding",
    "site-shortlist": "real estate",
    "lease": "legal",
    "extras": "legal",
    "buildout-chicago": "equipment",
    "buildout-local": "equipment",
    "hire": "accounting",
    "allergen": "food safety training",
    "structure": "legal",
    "tax": "accounting",
    "cert-chicago": "food safety training",
    "cert-suburb": "food safety training",
    "handlers": "food safety training",
    "zoning-chicago": "real estate",
    "zoning-suburb": "real estate",
    "kitchen": "kitchen",
    "truck-chicago": "equipment",
    "retail-chicago": "legal",
    "truck-kitchen-chicago": "legal",
    "caterer-chicago": "legal",
    "packaged-chicago": "legal",
    "state-permit": "legal",
    "food-evanston": "legal",
    "food-skokie": "legal",
    "food-oakpark": "legal",
    "food-stickney": "legal",
    "food-suburb": "legal",
    "plan-review-county": "legal",
    "food-county": "legal",
    "truck-county": "legal",
    "gbl-county": "legal",
    "packaged-local": "legal",
    "truck-fire-chicago": "equipment",
}
# In memory, so each Vercel server copy counts separately.
SIGNIN_LIMIT = 10
SIGNIN_WINDOW = 3600
_signin_hits: dict[str, deque] = defaultdict(deque)
NAMED_PLACES = (
    ("oak park", "oakpark"),
    ("oakpark", "oakpark"),
    ("evanston", "evanston"),
    ("skokie", "skokie"),
    ("stickney", "stickney"),
    ("unincorporated", "unincorporated"),
)
SUBURB_PLACES = {"suburb", "evanston", "skokie", "oakpark", "stickney", "unincorporated"}


def limit_signin(request: Request) -> None:
    visitor = request.headers.get("x-forwarded-for") if os.getenv("VERCEL") else None
    if not visitor:
        visitor = request.client.host if request.client else "unknown"
    hits = _signin_hits[visitor]
    now = time.time()
    while hits and hits[0] < now - SIGNIN_WINDOW:
        hits.popleft()
    if len(hits) >= SIGNIN_LIMIT:
        raise HTTPException(429, "You have reached the hourly limit for sign-in attempts. Try again later.")
    hits.append(now)


def saved_place(saved: dict) -> str:
    if saved["area_kind"] == "chicago":
        return "chicago"
    stored = saved.get("vibe")
    if stored in SUBURB_PLACES:
        return stored
    neighborhood = (saved.get("neighborhood") or "").casefold()
    for name, place in NAMED_PLACES:
        if name in neighborhood:
            return place
    return "suburb"


def enabled() -> bool:
    return bool(os.getenv("SUPABASE_URL", "").strip() and os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip())


def tokens(request: Request) -> tuple[str, str] | None:
    pair = request.cookies.get("access"), request.cookies.get("refresh")
    return pair if all(pair) else None


def need_tokens(request: Request) -> tuple[str, str]:
    pair = tokens(request) if enabled() else None
    if not pair:
        raise HTTPException(401, "Sign in first.")
    return pair


def remember(request: Request, response: Response, payload: dict) -> None:
    for name in ("access", "refresh"):
        response.set_cookie(
            name, payload[f"{name}_token"], max_age=HOUR, httponly=True, samesite="lax",
            secure=bool(os.getenv("VERCEL")) or request.url.scheme == "https",
        )


def forget(response: Response) -> None:
    response.delete_cookie("access")
    response.delete_cookie("refresh")


# Supabase error codes a visitor can understand or act on. Anything else gets a general message.
SIGNUP_ERRORS = {
    "over_email_send_rate_limit": "We can't send any more confirmation emails right now. Please try again in an hour. You can keep using your plan without an account.",
    "email_address_not_authorized": "We can't send a confirmation email to that address yet. You can keep using your plan without an account.",
    "email_address_invalid": "That email address doesn't look right. Check it and try again.",
    "weak_password": "Please choose a stronger password.",
}


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=6, max_length=200)


class Signup(Login):
    business_name: str = Field(min_length=1, max_length=160)


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    business: str
    place: str
    area: str = Field(default="", max_length=80)


def need_accounts() -> None:
    if not enabled():
        raise HTTPException(503, "Accounts aren't set up on this site yet.")


@router.post("/signup")
def signup(body: Signup, request: Request, response: Response) -> dict:
    need_accounts()
    limit_signin(request)
    try:
        payload = auth.signup(body.email, body.password, body.business_name)
    except Exception as exc:
        code = getattr(exc, "code", None)
        log.warning("signup failed: %s %s", type(exc).__name__, code)
        raise HTTPException(400, SIGNUP_ERRORS.get(code, "We couldn't create that account. Check your details, or sign in if you already have one."))
    if payload["needs_confirmation"]:
        return {"email": body.email, "confirm": True}
    remember(request, response, payload)
    return {"email": payload["email"], "confirm": False}


@router.post("/login")
def login(body: Login, request: Request, response: Response) -> dict:
    need_accounts()
    limit_signin(request)
    try:
        payload = auth.login(body.email, body.password)
    except Exception as exc:
        log.warning("login failed: %s", type(exc).__name__)
        raise HTTPException(400, "We couldn't sign you in. Check your email and password, and confirm your email if you just signed up.")
    remember(request, response, payload)
    return {"email": payload["email"]}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    pair = tokens(request)
    if pair and enabled():
        try:
            auth.logout(*pair)
        except Exception as exc:  # The cookies go either way.
            log.warning("logout failed: %s", type(exc).__name__)
    forget(response)
    return {"ok": True}


@router.get("/me")
def me(request: Request, response: Response) -> dict:
    """Who is signed in, plus the business they saved."""
    pair = tokens(request) if enabled() else None
    if not pair:
        return {"email": None, "profile": None}
    try:
        user = auth.current_user(pair[0])
    except Exception:
        user = None
    if not user:
        forget(response)
        return {"email": None, "profile": None}
    try:
        saved = profiles.get_profile(*pair)
    except Exception as exc:
        log.warning("profile could not be loaded: %s", type(exc).__name__)
        saved = None
    if saved:
        business = next((k for k, v in FOOD_TYPE.items() if v == saved["food_type"]), None)
        place = saved_place(saved)
        saved = {"name": saved["name"], "business": business, "place": place, "area": saved["neighborhood"] or ""}
    return {"email": user["email"], "profile": saved}


@router.post("/profile")
def save(body: Profile, request: Request) -> dict:
    pair = need_tokens(request)
    if body.business not in FOOD_TYPE:
        raise HTTPException(404, "Unknown business type.")
    try:
        profiles.save_profile(
            *pair,
            name=body.name,
            food_type=FOOD_TYPE[body.business],
            area_kind="chicago" if body.place == "chicago" else "suburban_cook",
            neighborhood=body.area or None,
            vibe=body.place or None,
        )
    except Exception as exc:
        log.warning("profile could not be saved: %s", type(exc).__name__)
        raise HTTPException(502, "We couldn't save that. Sign in again and retry.")
    return {"ok": True}


def listed_providers(request: Request, step_id: str, business: str, place: str, area: str) -> list[dict]:
    """Providers from our own list. Supabase only shows the list to signed-in people."""
    pair, step = tokens(request), PROVIDER_STEP.get(step_id)
    if not (enabled() and pair and step):
        return []
    profile = {
        "food_type": FOOD_TYPE[business],
        "area_kind": "chicago" if place == "chicago" else "suburban_cook",
        "neighborhood": area,
    }
    try:
        rows = profiles.providers_for(profile, step, access_token=pair[0], refresh_token=pair[1])[:5]
        rows = profiles.explain(profile, rows)
    except Exception as exc:
        log.warning("provider list could not be read: %s", type(exc).__name__)
        return []
    return [
        {
            "name": r["name"],
            "what": r.get("why") or f"Listed with Deviate for {step}",
            "url": r.get("website") or r.get("source_url") or "",
            "sponsored": bool(r.get("sponsored")),
        }
        for r in rows
    ]
