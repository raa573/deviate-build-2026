"""The combined site, with Supabase, Claude and Tavily replaced by fakes."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

import auth
import profiles
import scout
from deviate import accounts
from deviate import app as site

SESSION = {"user_id": "u1", "email": "a@example.com", "access_token": "A", "refresh_token": "R"}


@pytest.fixture
def web(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "key")
    site._hits.clear()
    accounts._signin_hits.clear()
    return TestClient(site.app)


@pytest.fixture
def signed_in(web, monkeypatch):
    monkeypatch.setattr(auth, "login", lambda email, password: SESSION)
    monkeypatch.setattr(auth, "current_user", lambda token: {"user_id": "u1", "email": "a@example.com"})
    assert web.post("/api/login", json={"email": "a@example.com", "password": "secret1"}).status_code == 200
    return web


def test_site_works_without_supabase(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    web = TestClient(site.app)
    assert web.get("/api/options").json()["accounts"] is False
    assert web.get("/api/me").json() == {"email": None, "profile": None}
    assert web.post("/api/login", json={"email": "a@example.com", "password": "secret1"}).status_code == 503


def test_login_keeps_tokens_out_of_the_page(web, monkeypatch):
    monkeypatch.setattr(auth, "login", lambda email, password: SESSION)
    r = web.post("/api/login", json={"email": "a@example.com", "password": "secret1"})
    assert r.json() == {"email": "a@example.com"}
    assert all("HttpOnly" in c for c in r.headers.get_list("set-cookie"))


def test_failed_login_gives_no_detail(web, monkeypatch):
    def fail(email, password):
        raise RuntimeError("internal detail")

    monkeypatch.setattr(auth, "login", fail)
    r = web.post("/api/login", json={"email": "a@example.com", "password": "secret1"})
    assert r.status_code == 400 and "internal" not in r.text


def test_profile_needs_sign_in_then_round_trips(web, monkeypatch, request):
    body = {"name": "La Esquina", "business": "truck", "place": "chicago", "area": "Pilsen"}
    assert web.post("/api/profile", json=body).status_code == 401
    signed_in = request.getfixturevalue("signed_in")
    saved = {}
    monkeypatch.setattr(profiles, "save_profile", lambda a, r, **fields: saved.update(fields))
    assert signed_in.post("/api/profile", json=body).status_code == 200
    assert saved["food_type"] in profiles.FOOD_TYPES and saved["area_kind"] in profiles.AREA_KINDS
    monkeypatch.setattr(profiles, "get_profile", lambda a, r: saved)
    assert signed_in.get("/api/me").json()["profile"] == body


def test_listed_providers_come_first_and_show_sponsored(signed_in, monkeypatch):
    rows = [{"name": n, "step": "kitchen", "website": "https://x.example", "sponsored": n == "B"} for n in "ABC"]
    monkeypatch.setattr(profiles, "_load_providers", lambda a, r: rows)
    monkeypatch.setattr(profiles, "explain", lambda profile, found: found)
    r = signed_in.post("/api/providers", json={"step_id": "kitchen", "business": "truck", "area": "Pilsen"}).json()
    assert [(p["name"], p["sponsored"]) for p in r["listed"]] == [("B", True), ("A", False), ("C", False)]


def test_market_uses_food_scout_without_licenses(web, monkeypatch):
    monkeypatch.setattr(scout, "build_section", lambda s: {**s, "text": "ok", "sources": [{"url": "u"}]})
    monkeypatch.setattr(scout, "build_actions", lambda *a: "do this")
    r = web.post("/api/market", json={"business": "truck", "place": "chicago", "area": "Pilsen"}).json()
    assert r["actions"] == "do this" and len(r["sections"]) == 4
    assert not any("icense" in s["title"] for s in r["sections"])


def test_hosted_site_secures_cookies_and_limits_each_visitor(web, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr(auth, "login", lambda email, password: SESSION)
    r = web.post("/api/login", json={"email": "a@example.com", "password": "secret1"})
    assert all("Secure" in c for c in r.headers.get_list("set-cookie"))
    monkeypatch.setattr(scout, "build_section", lambda s: {**s, "text": "ok", "sources": [{"url": "u"}]})
    monkeypatch.setattr(scout, "build_actions", lambda *a: "do this")
    body = {"business": "truck", "place": "chicago", "area": "Pilsen"}
    codes = [web.post("/api/market", json=body, headers={"x-forwarded-for": "1.1.1.1"}).status_code for _ in range(7)]
    assert codes == [200] * 6 + [429]
    assert web.post("/api/market", json=body, headers={"x-forwarded-for": "2.2.2.2"}).status_code == 200


def test_listed_provider_steps_map_to_categories():
    for step in (
        "retail-chicago", "truck-kitchen-chicago", "caterer-chicago", "packaged-chicago",
        "state-permit", "food-evanston", "food-skokie", "food-oakpark", "food-stickney",
        "food-suburb", "plan-review-county", "food-county", "truck-county", "gbl-county",
        "packaged-local",
    ):
        assert accounts.PROVIDER_STEP[step] == "legal"
    assert accounts.PROVIDER_STEP["truck-fire-chicago"] == "equipment"
    assert "labels-home" not in accounts.PROVIDER_STEP
    assert "labels-packaged" not in accounts.PROVIDER_STEP


def test_money_searches_use_the_current_year(monkeypatch):
    class Later(date):
        @classmethod
        def today(cls):
            return date(2031, 6, 1)

    monkeypatch.setattr(scout, "date", Later)
    sections = scout.sections_for("Tacos", "Food truck", scout.CHICAGO, "Pilsen", "Planning to open")
    money = next(section for section in sections if section["key"] == "money")
    assert [q["query"] for q in money["queries"]] == [
        "Chicago Cook County small business grant loan program 2031",
        "Chicago food business food truck grant loan microloan 2031",
    ]


def test_saved_suburbs_come_back_selected(signed_in, monkeypatch):
    saved = {}
    monkeypatch.setattr(profiles, "save_profile", lambda a, r, **fields: saved.update(fields))
    monkeypatch.setattr(profiles, "get_profile", lambda a, r: dict(saved))

    def assert_round_trip(place, area):
        body = {"name": "La Esquina", "business": "truck", "place": place, "area": area}
        assert signed_in.post("/api/profile", json=body).status_code == 200
        assert signed_in.get("/api/me").json()["profile"] == body

    for place in ("evanston", "skokie", "oakpark", "stickney", "unincorporated"):
        assert_round_trip(place, "")
        assert_round_trip(place, "Main")
    assert_round_trip("suburb", "Cicero")
    assert_round_trip("chicago", "Pilsen")
    saved.clear()
    saved.update({"name": "La Esquina", "food_type": "food truck", "area_kind": "suburban_cook", "neighborhood": None})
    assert signed_in.get("/api/me").json()["profile"]["place"] == "suburb"
    saved["neighborhood"] = "Evanston"
    assert signed_in.get("/api/me").json()["profile"]["place"] == "evanston"


def test_signin_limit_is_separate_from_live_lookups(web, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr(auth, "login", lambda email, password: SESSION)
    monkeypatch.setattr(auth, "signup", lambda email, password, name: {**SESSION, "needs_confirmation": False})
    headers = {"x-forwarded-for": "9.9.9.9"}
    login = {"email": "a@example.com", "password": "secret1"}
    codes = [web.post("/api/login", json=login, headers=headers).status_code for _ in range(10)]
    assert codes == [200] * 10
    assert web.post("/api/login", json=login, headers=headers).status_code == 429
    signup = {**login, "business_name": "La Esquina"}
    assert web.post("/api/signup", json=signup, headers=headers).status_code == 429
    assert web.post("/api/login", json=login, headers={"x-forwarded-for": "8.8.8.8"}).status_code == 200
    monkeypatch.setattr(scout, "build_section", lambda s: {**s, "text": "ok", "sources": [{"url": "u"}]})
    monkeypatch.setattr(scout, "build_actions", lambda *a: "do this")
    body = {"business": "truck", "place": "chicago", "area": "Pilsen"}
    assert web.post("/api/market", json=body, headers=headers).status_code == 200


def test_signup_explains_the_email_limit(web, monkeypatch):
    def fail(email, password, name):
        error = RuntimeError("internal detail")
        error.code = "over_email_send_rate_limit"
        raise error

    monkeypatch.setattr(auth, "signup", fail)
    body = {"email": "a@example.com", "password": "secret1", "business_name": "Tacos"}
    r = web.post("/api/signup", json=body)
    assert r.status_code == 400 and "confirmation emails" in r.text and "internal" not in r.text


def test_ask_deviate_is_on_every_page_and_answers_before_a_plan_exists(web, monkeypatch):
    for page in ("/", "/about"):
        html = web.get(page).text
        assert "/static/ask.js" in html and 'href="/about"' in html.split("<main>")[0]
    assert "Ask Deviate" in web.get("/static/ask.js").text

    class Block:
        type, text = "text", "Call the Small Business Center.\nSources:\nhttps://www.chicago.gov/sbc"

    class FakeClaude:
        def __init__(self):
            self.messages = self

        def create(self, **kwargs):
            assert "not yet chosen" in kwargs["system"]
            return type("Reply", (), {"content": [Block()]})()

    monkeypatch.setattr(site, "Anthropic", FakeClaude)
    monkeypatch.setattr(site, "TavilyClient", lambda: None)
    r = web.post("/api/ask", json={"question": "Where do I start?", "answers": {}})
    assert r.status_code == 200 and r.json()["answer"] == "Call the Small Business Center."
