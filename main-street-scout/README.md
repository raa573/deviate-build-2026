# Food Scout by Deviate

**Deviate: Do Something Different.** Food Scout walks anyone in Cook County, Illinois from a food business idea to opening day. The owner enters a business name, picks one of six food business types, says whether it is in the City of Chicago or a suburban Cook County town, names the neighborhood or town, and says whether the business is open yet. In about 20 to 25 seconds, Food Scout searches the live web and returns a one-page brief with every claim linked to its public source.

Built for the "Main Street" track of the Claude plus Tavily Build Day, 2026-12-12.

**Live site:** https://deviate-food-scout.vercel.app

## Food business types

Restaurant or cafe, food truck, caterer, bakery, home-based cottage food seller, and packaged food maker. Each type has its own license searches, for example the Chicago mobile food license for trucks, cottage food registration for home sellers, and the wholesale food license for packaged food.

## What the brief covers

1. **Three actions for this week.** Each action names the finding it comes from and carries that finding's source link.
2. **Knowing the local market.** Nearby food competitors, what customers praise, what they complain about, and the gap the business could fill.
3. **Finding customers.** Upcoming food events, farmers markets, festivals, openings and local groups where the owner can reach customers.
4. **Where to cook.** Shared commercial kitchens, commissaries and food business incubators, with costs and application steps when the sources list them.
5. **Money on the table.** City of Chicago, Cook County, State of Illinois and nonprofit grants and loans, with who qualifies and the deadline when the source lists one.
6. **Licenses and health inspection.** In Chicago: the retail food establishment license, the health inspection by the Chicago Department of Public Health, and the Food Service Sanitation Manager Certificate. In the suburbs: the town's business license and the Cook County Department of Public Health (or the town's own health department where the sources show one, such as Evanston). For a business still being planned, the steps come in the order to tackle them.

The brief downloads as a Markdown file (plain text with simple formatting that opens in any text editor).

## How it works

1. The owner fills in the form.
2. For each of the five research sections, the engine runs two or three targeted web searches through Tavily, a search service built for AI tools. Searches for programs and rules favor official government sites (chicago.gov, cookcountyil.gov, cookcountypublichealth.org, illinois.gov, sba.gov).
3. Claude (model `claude-sonnet-5-5`) writes each section using only the search results it was given, and cites a link after every claim. It is told to leave out anything the sources do not support.
4. The license section starts from Deviate's checked fees in `deviate/plan.json`, each read from an official page. When a web source gives a different fee, the checked one is used. Government fees that appear only on unofficial sites are left out.
5. The five sections run at the same time. A final Claude call turns them into three actions for this week.
6. If one section fails, the rest of the brief still appears, with a short notice in the failed section.

## Files

| File | Purpose |
|---|---|
| `scout.py` | The engine: the food business types, the searches, the Claude calls, and the downloadable version of the brief |
| `app.py` | The quick local page for demos, built with Streamlit (a Python tool that turns a script into a web page) |
| `web/index.html` | A plain web page version of the form and the brief, for putting Food Scout online |
| `web/api/brief.py` | A small program that runs on the web host: it takes the five form answers and sends back the finished brief |
| `web/api/_path.py` | The 21-step restaurant launch path and the local helpers (people and offices) for each step. Edit facts here; the page and Ask Deviate both read it. Set a helper's `checked` date only after confirming it against a public source |
| `web/api/ask.py` | Ask Deviate: answers questions with Claude (`claude-sonnet-5-5`) using only the launch path library plus a live search of official sites, links every claim, and ends with the local person to call next. `GET /api/ask` returns the path for the page |
| `web/deploy.sh` | Copies the engine, the checked fees and the About page next to that program and publishes the web version to Vercel (a free web hosting service) |
| `requirements.txt` | The Python packages the local page needs |
| `.env.example` | A blank copy of the private settings file, showing which keys are expected |
| `CLAUDE.md` | Instructions for each teammate's coding agent: the rules to follow, how to run the app, and how to work from a board task |
| `DEMO_SCRIPT.md` | The 90-second demo, with the form answers to use |
| `DEVIATE_OVERVIEW.md` | The product vision and pitch overview |

## For teammates and their agents: using the engine

Everything runs through one call in `scout.py`:

```python
import scout
brief = scout.build_brief(name, kind, where, area, stage)
```

- `name`: the business name, for example "La Esquina Tacos".
- `kind`: one of the six names in `scout.FOOD_TYPES`, for example "Food truck".
- `where`: `scout.CHICAGO` ("City of Chicago") or `scout.SUBURB` ("Suburban Cook County").
- `area`: the neighborhood or town, for example "Pilsen" or "Evanston".
- `stage`: "Planning to open" or "Already open".

It returns `{"actions": text, "sections": [{"title", "text", "sources": [{"title", "url", "content"}]}]}`, where every text is Markdown with source links. `scout.to_markdown(name, kind, where, area, stage, brief)` turns it into the downloadable file.

A website in any language can use the web version instead: send the same five answers as JSON (a standard text format for data) to `/api/brief` and the brief comes back as JSON with `name`, `subtitle`, `actions`, `sections` and `markdown`.

The engine needs two keys, kept only in private settings and never in code: `TAVILY_API_KEY` and `ANTHROPIC_API_KEY`.

## Run it on your own computer

These commands go in the Terminal app, from inside this folder.

One-time setup creates a private Python environment for this project and installs its packages:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Next, copy `.env.example` to `.env` and paste your Tavily key after `TAVILY_API_KEY=` and your Anthropic key after `ANTHROPIC_API_KEY=`.

Then start the page, which opens at http://localhost:8501:

```bash
.venv/bin/streamlit run app.py
```

## Put it online

From the `web` folder, with the Vercel command line tool installed and signed in, add the two keys as private settings once, then publish:

```bash
vercel env add TAVILY_API_KEY production
```

```bash
vercel env add ANTHROPIC_API_KEY production
```

```bash
./deploy.sh
```

## Limits

- The brief is only as good as what the live search finds that day. Verify key facts, especially deadlines, fees and amounts, before acting.
- It is general guidance, not legal, tax or financial advice.
- It uses public web data only. It stores nothing about the businesses that are searched.
- Each brief costs a few cents in search and Claude usage, paid by whoever owns the keys.
