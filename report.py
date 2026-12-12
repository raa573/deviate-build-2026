"""The numbers to bring to a provider conversation.

Run:
    uv run report.py              # the last 30 days
    uv run report.py --days 7
    uv run report.py --requests   # also list introduction requests waiting to be passed on

Needs SUPABASE_URL and SUPABASE_SECRET_KEY in .env. The request list holds founders' contact
details: read it here, and never paste it into GitHub, the team board or a chat.
"""

from __future__ import annotations

import argparse
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

from deviate.tracking import clean

PAGE = 1000


def fetch(table: str, columns: str, since: str) -> list[dict]:
    from supabase import create_client

    sb = create_client(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    rows, start = [], 0
    while True:
        page = sb.table(table).select(columns).gte("at", since).order("at").range(start, start + PAGE - 1).execute().data
        rows += page
        if len(page) < PAGE:
            return rows
        start += PAGE


def summarize(events: list[dict], intros: list[dict]) -> dict:
    """Turn raw rows into the counts we quote. Founders are counted once each, by their browser id."""
    people = lambda rows: len({r["visitor"] for r in rows if r.get("visitor")})  # noqa: E731
    of = lambda kind: [e for e in events if e["kind"] == kind]  # noqa: E731
    # Each founder counts once per provider, so reloading a page or clicking twice cannot pad a number.
    seen: dict[str, dict] = defaultdict(lambda: {"shown": set(), "clicks": set(), "intros": 0, "sponsored": False})
    for e in events:
        if e["kind"] in ("shown", "click") and e.get("provider"):
            row = seen[clean(e["provider"])]
            row["shown" if e["kind"] == "shown" else "clicks"].add(e.get("visitor") or "")  # Events with no browser id count as one founder in total.
            row["sponsored"] = row["sponsored"] or bool(e.get("sponsored"))
    asked = {((r.get("email") or "").strip().lower(), clean(r["provider"])) for r in intros}  # One per person per provider.
    for _, name in asked:
        seen[name]["intros"] += 1
    providers = {k: {**v, "shown": len(v["shown"]), "clicks": len(v["clicks"])} for k, v in seen.items()}
    return {
        "visitors": people(of("visit")),
        "planners": people(of("plan")),
        "searchers": people(of("search")),
        "intros": len(asked),
        "by_business": Counter(e["business"] for e in {e["visitor"]: e for e in of("plan")}.values() if e.get("business")),
        "by_step": Counter(e["step_id"] for e in of("search") if e.get("step_id")),
        "by_area": Counter(clean(e["area"]).title() for e in of("search") if e.get("area")),
        "providers": dict(sorted(providers.items(), key=lambda kv: (-kv[1]["intros"], -kv[1]["clicks"], -kv[1]["shown"]))),
    }


def show(s: dict, days: int) -> None:
    print(f"\nDeviate, last {days} days\n")
    print(f"  Founders who visited:              {s['visitors']}")
    print(f"  Founders who built a plan:         {s['planners']}")
    print(f"  Founders who searched for help:    {s['searchers']}")
    print(f"  Introduction requests:             {s['intros']}")
    for title, counts in (("Plans by business type", s["by_business"]), ("Help searches by step", s["by_step"]), ("Help searches by area", s["by_area"])):
        if counts:
            print(f"\n{title}")
            for name, n in counts.most_common(10):
                print(f"  {n:>5}  {name}")
    if s["providers"]:
        print("\nProviders: founders who saw them, founders who clicked, introduction requests")
        for name, c in list(s["providers"].items())[:40]:
            print(f"  {c['shown']:>5} {c['clicks']:>5} {c['intros']:>5}  {name}{'  (sponsored)' if c['sponsored'] else ''}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--requests", action="store_true", help="list introduction requests not yet passed on")
    args = parser.parse_args()
    load_dotenv()
    since = (datetime.now(timezone.utc) - timedelta(days=args.days)).isoformat()
    events = fetch("site_events", "kind, visitor, business, area, step_id, provider, sponsored", since)
    intros = fetch("intro_requests", "at, name, email, phone, note, provider, provider_url, step_id, area, status", since)
    show(summarize(events, intros), args.days)
    if args.requests:
        waiting = [r for r in intros if r["status"] == "new"]
        print(f"Introduction requests waiting: {len(waiting)}")
        for r in waiting:
            r = {k: clean(v) if isinstance(v, str) else v for k, v in r.items()}  # Typed by strangers. Keep it printable.
            contact = ", ".join(x for x in (r["email"], r["phone"]) if x)
            print(f"\n  {r['at'][:10]}  {r['name']} ({contact})\n    wants: {r['provider']} {r['provider_url']}\n    step: {r['step_id']}  area: {r['area']}")
            if r["note"]:
                print(f"    note: {r['note']}")
        print()


if __name__ == "__main__":
    main()
