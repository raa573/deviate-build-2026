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


@pytest.fixture
def counted(web, monkeypatch):
    """The site with counting switched on and the database replaced by a list."""
    from deviate import tracking

    saved = []
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "secret")
    monkeypatch.setattr(tracking, "_insert", lambda table, rows: saved.extend((table, r) for r in rows))
    tracking._event_hits.clear()
    tracking._intro_hits.clear()
    return web, saved


# The stamp the server would have put on this provider when it showed it, with the test secret key.
STAMP = "1a0388d0e2c0b042d20412927781b6f5"
INTRO = {
    "name": "Ana Lopez", "email": "ana@example.com", "consent": True, "provider": "Pilsen Kitchen",
    "provider_url": "https://kitchen.example", "source": "search", "step_id": "kitchen", "business": "truck",
    "place": "chicago", "area": "Pilsen", "token": STAMP,
}


def test_counting_is_off_without_the_secret_key(web, monkeypatch):
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    assert web.get("/api/options").json()["counting"] is False
    assert web.post("/api/event", json={"kind": "visit"}).status_code == 200
    assert web.post("/api/intro", json=INTRO).status_code == 503


def test_events_are_counted_without_names(counted):
    web, saved = counted
    assert web.get("/api/options").json()["counting"] is True
    body = {"kind": "click", "visitor": "abc-123", "business": "truck", "step_id": "kitchen", "provider": "Pilsen Kitchen",
            "provider_url": "https://kitchen.example", "source": "search", "token": STAMP}
    assert web.post("/api/event", json=body, headers={"x-forwarded-for": "9.9.9.9"}).status_code == 200
    table, row = saved[0]
    assert table == "site_events" and row["kind"] == "click" and row["provider"] == "Pilsen Kitchen"
    assert "9.9.9.9" not in str(row) and not {"name", "email", "phone", "token"} & set(row)
    assert web.post("/api/event", json={"kind": "made-up"}).status_code == 422


def test_a_database_failure_never_breaks_counting(counted, monkeypatch):
    from deviate import tracking

    web, _ = counted

    def fail(table, rows):
        raise RuntimeError("database is down")

    monkeypatch.setattr(tracking, "_insert", fail)
    assert web.post("/api/event", json={"kind": "visit"}).status_code == 200
    r = web.post("/api/intro", json=INTRO)
    assert r.status_code == 502 and "database" not in r.text


def test_intro_needs_consent_and_a_real_email(counted):
    web, saved = counted
    assert web.post("/api/intro", json={**INTRO, "consent": False}).status_code == 422
    assert web.post("/api/intro", json={**INTRO, "email": "not an email"}).status_code == 422
    assert web.post("/api/intro", json={**INTRO, "website": "http://spam.example"}).status_code == 200
    assert saved == []
    assert web.post("/api/intro", json={**INTRO, "name": "  Ana Lopez "}).status_code == 200
    table, row = saved[0]
    assert table == "intro_requests" and row["name"] == "Ana Lopez" and row["consent"] is True
    assert "website" not in row


def test_only_providers_the_site_showed_can_be_counted(counted):
    from deviate import tracking

    web, saved = counted
    click = {"kind": "click", "step_id": "kitchen", "provider": "Pilsen Kitchen", "provider_url": "https://kitchen.example", "source": "search"}
    for forged in (click, {**click, "token": "0" * 32}, {**click, "token": STAMP, "provider": "Someone Else"}, {**click, "token": STAMP, "sponsored": True}):
        assert web.post("/api/event", json=forged).status_code == 200
    assert web.post("/api/intro", json={**INTRO, "token": ""}).status_code == 400
    assert web.post("/api/intro", json={**INTRO, "provider": "Someone Else"}).status_code == 400
    assert saved == []
    assert tracking.stamp("kitchen", "search", [{"name": "Pilsen Kitchen", "url": "https://kitchen.example"}])[0]["token"] == STAMP


def test_stored_text_has_no_control_characters(counted):
    web, saved = counted
    assert web.post("/api/intro", json={**INTRO, "name": "Ana\x1b[2J Lopez", "note": "call\x07 me\u202e"}).status_code == 200
    assert saved[0][1]["name"] == "Ana[2J Lopez" and saved[0][1]["note"] == "call me"


def test_intro_requests_are_limited_each_hour(counted):
    web, saved = counted
    codes = [web.post("/api/intro", json=INTRO).status_code for _ in range(6)]
    assert codes == [200] * 5 + [429] and len(saved) == 5


def test_provider_search_counts_what_it_showed(counted, signed_in, monkeypatch):
    web, saved = counted
    rows = [{"name": n, "step": "kitchen", "website": "https://x.example", "sponsored": n == "B"} for n in "ABC"]
    monkeypatch.setattr(profiles, "_load_providers", lambda a, r: rows)
    monkeypatch.setattr(profiles, "explain", lambda profile, found: found)
    web.post("/api/providers", json={"step_id": "kitchen", "business": "truck", "area": "Pilsen", "visitor": "abc"})
    kinds = [row["kind"] for _, row in saved]
    assert kinds == ["search", "shown", "shown", "shown"]
    shown = [row for _, row in saved if row["kind"] == "shown"]
    assert {r["provider"] for r in shown} == {"A", "B", "C"} and all(r["source"] == "listed" and r["visitor"] == "abc" for r in shown)
    assert [r["sponsored"] for r in shown if r["provider"] == "B"] == [True]


def test_report_counts_each_founder_once():
    import report

    events = [
        {"kind": "visit", "visitor": "a"}, {"kind": "visit", "visitor": "a"}, {"kind": "visit", "visitor": "b"},
        {"kind": "plan", "visitor": "a", "business": "truck"}, {"kind": "plan", "visitor": "a", "business": "truck"},
        {"kind": "search", "visitor": "a", "step_id": "kitchen", "area": "pilsen"},
        {"kind": "shown", "visitor": "a", "provider": "Pilsen Kitchen"},
        {"kind": "click", "visitor": "a", "provider": "Pilsen Kitchen"},
    ]
    s = report.summarize(events, [{"provider": "Pilsen Kitchen"}])
    assert (s["visitors"], s["planners"], s["searchers"], s["intros"]) == (2, 1, 1, 1)
    assert s["by_business"] == {"truck": 1} and s["by_area"] == {"Pilsen": 1}
    assert s["providers"]["Pilsen Kitchen"] == {"shown": 1, "clicks": 1, "intros": 1, "sponsored": False}
    again = events + [{"kind": "click", "visitor": "a", "provider": "Pilsen Kitchen"}] * 50
    again += [{"kind": "click", "visitor": "", "provider": "Pilsen Kitchen"}] * 50
    twice = [{"provider": "Pilsen Kitchen", "email": "Ana@example.com"}, {"provider": "Pilsen Kitchen", "email": "ana@example.com"}]
    s = report.summarize(again, twice)
    assert s["providers"]["Pilsen Kitchen"]["clicks"] == 2 and s["providers"]["Pilsen Kitchen"]["intros"] == 1 and s["intros"] == 1
