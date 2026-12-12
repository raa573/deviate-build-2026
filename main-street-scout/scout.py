"""Food Scout core (Deviate): live web search (Tavily) plus Claude writing.

Food businesses only, Cook County, Illinois (Chicago and the suburbs). Each brief
section runs its own targeted searches, then one Claude call writes the section from
those sources only. A final call turns the sections into three actions.
Run directly for a smoke test:  .venv/bin/python scout.py
"""

import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()
# A blank ANTHROPIC_API_KEY line would block the saved-login fallback, so drop it.
if not os.getenv("ANTHROPIC_API_KEY", "").strip():
    os.environ.pop("ANTHROPIC_API_KEY", None)

MODEL = "claude-sonnet-5-5"
CHICAGO = "City of Chicago"
SUBURB = "Suburban Cook County"
GOV_DOMAINS = [
    "chicago.gov",
    "cookcountyil.gov",
    "cookcountypublichealth.org",
    "illinois.gov",
    "sba.gov",
]

# Each food business type: how to search for it, and the type-specific license search.
FOOD_TYPES = {
    "Restaurant or cafe": {
        "noun": "restaurant or cafe",
        "search": "restaurants cafes",
        "chicago_license": "Chicago retail food establishment license restaurant requirements",
        "suburb_license": "restaurant business license food service permit",
        "extra": "restaurant zoning build-out plan review health inspection steps",
    },
    "Food truck": {
        "noun": "food truck",
        "search": "food trucks",
        "chicago_license": "Chicago mobile food vendor license food truck requirements commissary",
        "suburb_license": "food truck mobile food vendor permit",
        "extra": "food truck commissary kitchen requirement parking rules inspection",
    },
    "Caterer": {
        "noun": "caterer",
        "search": "caterers catering companies",
        "chicago_license": "Chicago caterer license retail food establishment shared kitchen user license",
        "suburb_license": "catering business license food service permit",
        "extra": "catering business licensed kitchen requirement health inspection",
    },
    "Bakery": {
        "noun": "bakery",
        "search": "bakeries",
        "chicago_license": "Chicago bakery retail food establishment or wholesale food establishment license",
        "suburb_license": "bakery business license food service permit",
        "extra": "bakery health inspection wholesale versus retail license",
    },
    "Home-based cottage food seller": {
        "noun": "home-based cottage food seller",
        "search": "home bakers cottage food sellers",
        "chicago_license": "Chicago cottage food operation registration requirements",
        "suburb_license": "cottage food operation registration",
        "extra": "Illinois cottage food law home kitchen operation allowed foods sales limits labeling",
    },
    "Packaged food maker": {
        "noun": "packaged food maker",
        "search": "packaged food brands specialty food makers",
        "chicago_license": "Chicago wholesale food establishment license requirements",
        "suburb_license": "food manufacturing processing license",
        "extra": "Illinois packaged food manufacturer labeling requirements FDA food facility registration small business",
    },
}

SYSTEM = (
    "You write one-page briefs for people starting or running a food business in Cook County, "
    "Illinois (the City of Chicago and the suburban Cook County towns). Today is {today}. "
    "Use ONLY the numbered sources provided. After every claim, cite its source as a markdown "
    "link, e.g. ([Chicago Reader](https://...)). If the sources do not support a claim, leave it "
    "out; never invent names, dates, amounts or deadlines. Skip past events. Be specific and "
    "plain-spoken. Write without contractions, em dashes or curly quotes. Use short markdown "
    "bullets under bold sub-labels. State the fee for a government license, permit, registration or "
    "certificate only from a CHECKED BY DEVIATE source or an official government page. Otherwise leave "
    "the amount out and say to ask the office. No section heading; it is "
    "added for you. Keep the section under 250 words."
)


# Deviate's hand-checked steps and fees. deploy.sh copies the file next to the web function.
PLAN_FILES = (
    Path(__file__).with_name("_plan.json"),
    Path(__file__).resolve().parent.parent / "deviate" / "plan.json",
)
PLAN_BUSINESS = {
    "Restaurant or cafe": "restaurant",
    "Food truck": "truck",
    "Caterer": "caterer",
    "Bakery": "bakery",
    "Home-based cottage food seller": "cottage",
    "Packaged food maker": "packaged",
}
# These places run their own health department or are licensed by the county, so their steps differ.
PLAN_PLACES = {
    "evanston": "evanston",
    "skokie": "skokie",
    "oak park": "oakpark",
    "stickney": "stickney",
    "unincorporated": "unincorporated",
}


def checked_facts(kind: str, where: str, area: str) -> list[dict]:
    """Deviate's checked steps for this business and place, shaped like search results."""
    path = next((p for p in PLAN_FILES if p.exists()), None)
    if path is None:
        print("Food Scout: checked fees file not found, using web search only", file=sys.stderr)
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    place = "chicago"
    if where != CHICAGO:
        place = next((pid for word, pid in PLAN_PLACES.items() if word in area.lower()), "suburb")
    pages: dict[str, dict] = {}
    for step in data["steps"]:
        if PLAN_BUSINESS[kind] not in step["businesses"] or place not in step["places"] or not step["sources"]:
            continue
        source = step["sources"][0]
        page = pages.setdefault(
            source["url"],
            {"title": source["label"], "url": source["url"], "content": f"CHECKED BY DEVIATE on {data['checked']}."},
        )
        page["content"] += (
            f"\n- {step['title']}. {step['why']} Office: {step['office']['name']}. "
            f"Fee: {step['fee']['label']}. {step['tip']}"
        )
        if step["sources"][1:]:
            page["content"] += " Also supported by: " + ", ".join(f"{s['label']} {s['url']}" for s in step["sources"][1:])
    return list(pages.values())


def check_keys() -> list[str]:
    """Return the names of any missing keys. Claude can also use a saved Console login locally."""
    return [k for k in ("TAVILY_API_KEY",) if not os.getenv(k)]


def place_for(where: str, area: str) -> str:
    """Plain place name used in searches and prompts."""
    return f"{area}, Chicago" if where == CHICAGO else f"{area}, Cook County, Illinois"


def sections_for(name: str, kind: str, where: str, area: str, stage: str) -> list[dict]:
    """The research sections: title, searches, and writing instruction."""
    t = FOOD_TYPES[kind]
    place = place_for(where, area)
    year = date.today().year
    in_city = where == CHICAGO
    who = f"{name}, a {t['noun']} in {place} ({stage.lower()})"
    opening = stage == "Planning to open"
    compliance_title = "Licenses, health inspection and opening steps" if opening else "Licenses and health inspection"

    if in_city:
        license_queries = [
            {"query": t["chicago_license"], "include_domains": GOV_DOMAINS},
            {"query": "Chicago Food Service Sanitation Manager Certificate CDPH food inspection requirements"},
            {"query": f"Chicago {t['extra']}"},
        ]
        offices = (
            "City of Chicago offices: the Department of Business Affairs and Consumer Protection "
            "(BACP) for the license and the Chicago Department of Public Health (CDPH) for health "
            "inspection, where the sources say so"
        )
    else:
        license_queries = [
            {"query": f"{area} Illinois {t['suburb_license']}"},
            {
                "query": f"Cook County Department of Public Health food {t['noun']} permit plan review inspection",
                "include_domains": GOV_DOMAINS,
            },
            {"query": f"Illinois {t['extra']} food handler food protection manager certification"},
        ]
        offices = (
            f"suburban offices: the {area} village or city hall for the local business license, and "
            "the Cook County Department of Public Health for food permits and inspection (some "
            "suburbs run their own health department; say so only if the sources do)"
        )

    kitchen_queries = [
        {"query": "Chicago shared commercial kitchen rental food entrepreneurs hourly"},
        {"query": "Chicago kitchen incubator commissary food business program"},
    ]
    if not in_city:
        kitchen_queries[0] = {"query": f"commercial kitchen rental near {area} Illinois food business"}

    return [
        {
            "key": "market",
            "title": "Knowing the local market",
            "queries": [
                {"query": f"best {t['search']} {place} reviews"},
                {"query": f"{t['search']} {place} complaints prices", "max_results": 5},
            ],
            "instruction": (
                f"Business: {who}. Write the 'Knowing the local market' section: name nearby "
                f"food competitors of this {t['noun']}, what customers praise, what they complain "
                "about, and the gap this business could fill."
            ),
        },
        {
            "key": "customers",
            "title": "Finding customers",
            "queries": [
                {"query": f"{place} food festivals farmers markets events", "time_range": "month"},
                {"query": f"{place} new restaurant openings food news", "time_range": "month"},
            ],
            "instruction": (
                f"Business: {who}. Write the 'Finding customers' section: upcoming local food "
                "events, farmers markets, festivals, openings and news this business could ride, "
                "plus local groups or channels (chamber, neighborhood associations, markets, "
                "pop-ups) where it can reach customers. Include dates when the sources give them."
            ),
        },
        {
            "key": "kitchen",
            "title": "Where to cook: shared kitchens and incubators",
            "queries": kitchen_queries,
            "instruction": (
                f"Business: {who}. Write the 'Where to cook' section: shared commercial kitchens, "
                "commissaries and food business incubators in or near Cook County that this "
                f"{t['noun']} could use, with what each offers and its cost or application steps "
                "when the sources give them. If the business runs its own kitchen, focus on how a "
                "shared kitchen or incubator could help it test, cater or grow."
            ),
        },
        {
            "key": "money",
            "title": "Money on the table",
            "queries": [
                {"query": f"Chicago Cook County small business grant loan program {year}", "include_domains": GOV_DOMAINS},
                {"query": f"Chicago food business {t['noun']} grant loan microloan {year}"},
            ],
            "instruction": (
                f"Business: {who}. Write the 'Money on the table' section: City of Chicago, Cook "
                "County, State of Illinois and nonprofit grants, loans or programs a food business "
                "like this may qualify for. For each: who runs it, what it offers, who qualifies, "
                "and the deadline if the source gives one (say 'deadline not listed' otherwise)."
                + ("" if in_city else " Note when a program is for Chicago businesses only.")
            ),
        },
        {
            "key": "compliance",
            "title": compliance_title,
            "queries": license_queries,
            "checked": checked_facts(kind, where, area),
            "instruction": (
                f"Business: {who}. Write the '{compliance_title}' section: the food licenses, "
                "permits, health inspections, food safety certificates (such as the Food Service "
                "Sanitation Manager Certificate) and renewals that apply to this "
                f"{t['noun']}, "
                + ("in the order to tackle them when opening, " if opening else "")
                + f"and which office handles each. Use {offices}. Sources marked CHECKED BY DEVIATE were "
                "checked by our team against official pages. When another source gives a different fee, "
                "office or rule for the same thing, use the checked one and leave the other out. Note "
                "that this is general guidance, not legal advice."
            ),
        },
    ]


def search(query: str, **opts) -> list[dict]:
    """Run one Tavily search and return a list of {title, url, content}."""
    client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    params = {"search_depth": "advanced", "max_results": 6, **opts}
    resp = client.search(query=query, **params)
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")}
        for r in resp.get("results", [])
    ]


def gather(queries: list[dict]) -> list[dict]:
    """Run a section's searches and drop duplicate links."""
    seen, out = set(), []
    for q in queries:
        q = dict(q)
        for r in search(q.pop("query"), **q):
            if r["url"] and r["url"] not in seen:
                seen.add(r["url"])
                out.append(r)
    return out


def format_sources(results: list[dict]) -> str:
    return "\n\n".join(
        f"[{i}] {r['title']}\nURL: {r['url']}\n{r['content']}" for i, r in enumerate(results, 1)
    )


def ask_claude(prompt: str, max_tokens: int = 3000, title: str = "") -> str:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        output_config={"effort": "low"},
        system=SYSTEM.format(today=date.today().strftime("%B %d, %Y")),
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason == "refusal":
        return "_Claude declined to write this section._"
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    # The app adds headings itself, so remove any heading Claude puts on top.
    text = re.sub(r"\A#+ [^\n]*\n+", "", text)
    # Also drop a bold first line that just repeats the section title.
    first = re.match(r"\A\*\*([^*\n]+)\*\*[ \t]*\n+", text)
    head, ttl = (first.group(1).lower(), title.lower()) if first else ("", "")
    if first and ttl and (head in ttl or ttl in head or ("action" in ttl and "action" in head)):
        text = text[first.end():]
    return text


def build_section(section: dict) -> dict:
    """Search, then write. Errors stay inside the section so one failure never sinks the brief."""
    try:
        checked = section.get("checked", [])
        found = {r["url"]: r for r in gather(section["queries"])}
        # When a search also finds a checked page, keep both: our facts first, then the page text.
        results = [
            {**c, "content": f"{c['content']}\nFrom the page itself:\n{found.pop(c['url'])['content']}"}
            if c["url"] in found
            else c
            for c in checked
        ] + list(found.values())
        if not results:
            return {**section, "text": "_No public sources found for this section._", "sources": []}
        text = ask_claude(
            f"{section['instruction']}\n\nSOURCES:\n{format_sources(results)}", title=section["title"]
        )
        return {**section, "text": text, "sources": results}
    except Exception as exc:  # noqa: BLE001 - visitors see a plain notice, the log gets the detail
        print(f"Food Scout: {section['title']} failed: {exc!r}", file=sys.stderr)
        return {**section, "text": "_This section could not be built right now. Please try again._", "sources": []}


def build_actions(name: str, kind: str, where: str, area: str, sections: list[dict]) -> str:
    findings = "\n\n".join(f"## {s['title']}\n{s['text']}" for s in sections)
    noun = FOOD_TYPES[kind]["noun"]
    return ask_claude(
        f"Business: {name}, a {noun} in {place_for(where, area)}. Below are the findings of its "
        "brief. Write exactly three numbered actions the owner can take THIS WEEK. Each action "
        "must be concrete, name which finding it comes from in bold (e.g. **From Finding "
        "customers:**), and carry that finding's source link. Treat the links in the findings as "
        f"your sources.\n\nFINDINGS:\n{findings}",
        max_tokens=1500,
        title="Three actions for this week",
    )


def build_brief(name: str, kind: str, where: str, area: str, stage: str, on_progress=None) -> dict:
    """Build every section in parallel, then the three actions."""
    sections = sections_for(name, kind, where, area, stage)
    done = []
    with ThreadPoolExecutor(max_workers=len(sections)) as pool:
        for result in pool.map(build_section, sections):
            done.append(result)
            if on_progress:
                on_progress(f"Finished: {result['title']}")
    if on_progress:
        on_progress("Writing your three actions for this week")
    actions = build_actions(name, kind, where, area, done)
    return {"sections": done, "actions": actions}


def to_markdown(name: str, kind: str, where: str, area: str, stage: str, brief: dict) -> str:
    """The downloadable version of the brief."""
    parts = [
        f"# Food Scout by Deviate: {name}",
        f"{kind} in {place_for(where, area)}. {stage}. Prepared {date.today():%B %d, %Y}.",
        "## Three actions for this week",
        brief["actions"],
    ]
    for s in brief["sections"]:
        parts += [f"## {s['title']}", s["text"]]
    parts += ["---", "Built from public web sources found by live search. Verify before acting; not legal or financial advice."]
    return "\n\n".join(parts)


if __name__ == "__main__":
    missing = check_keys()
    if missing:
        sys.exit(f"Missing keys in .env: {', '.join(missing)}")
    args = ("Sample Tacos", "Food truck", CHICAGO, "Pilsen", "Planning to open")
    brief = build_brief(*args, on_progress=print)
    print(to_markdown(*args, brief))
