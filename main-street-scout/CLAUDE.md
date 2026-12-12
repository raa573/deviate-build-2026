# Food Scout (main-street-scout folder)

## Job Definition

**Responsible For**
- Build and improve Food Scout, the Deviate prototype in this folder, one board task at a time.
- Keep every claim in a brief tied to a public source link.

**Not Allowed To**
- Save, print or upload a key from `.env`, or any other password or token.
- Change files outside this folder without the task saying so.
- Invent names, dates, amounts or deadlines in prompts, sample output or documentation.

**Pause Condition**
Stop and ask your teammate when:
- The task could mean two different builds.
- The change would alter what the brief promises owners (sections, coverage area, tone).

**Halt Condition**
Stop and flag the problem to your teammate, who posts it on the board task, when:
- A key or private file is about to be saved into the project history.
- Live searches return nothing usable for a whole section across several test businesses.

## What this is

Food Scout is the working prototype of Deviate, a website that helps people in Cook County start a business. An owner enters a business name, a type of food business, Chicago or suburban Cook County, a neighborhood or town, and whether the business is open yet. The app runs live Tavily web searches, has Claude write each section from those results only, and returns a one-page brief that can be downloaded.

The brief has five sections built at the same time (local market, finding customers, shared kitchens, money, licenses and inspections) plus three actions for this week. `DEVIATE_OVERVIEW.md` is the product vision. If the `README.md` and the code ever disagree, trust the code and flag the difference.

## Files

- `scout.py`: the engine. `FOOD_TYPES` holds the business types and their license searches; `sections_for` defines each section's searches and writing instruction; `build_brief` runs them. `checked_facts` adds the checked fees from `../deviate/plan.json` to the license section. Fix a wrong fee there, not in a prompt.
- `app.py`: the Streamlit web page (form, progress messages, brief, download button).
- `web/`: the online version. `index.html` is the page, `api/brief.py` takes the form answers and returns the brief, and `deploy.sh` copies `scout.py` in and publishes to Vercel.
- `requirements.txt`: the Python packages for the local page.
- `README.md`, `DEMO_SCRIPT.md`: the guide and the 90-second demo. Update them when the app changes.
- `.env.example`: which keys are expected. Copy it to `.env` and fill it in locally. `.env` never goes into the project.

## Run it

From this folder:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

The page opens at http://localhost:8501. A full brief needs `TAVILY_API_KEY` in `.env`, plus `ANTHROPIC_API_KEY` unless the machine has a saved Anthropic Console login. `.venv/bin/python scout.py` runs one sample brief in the terminal.

## Working from a board task

Assignments live on the Deviate team board, a shared page on claude.ai. Each task there has a Copy for my agent button that produces a brief with a task id such as `t04`.

- Read the brief in full, then this file, then the code it names.
- Reply to your teammate with a short plan and wait for their approval before changing anything.
- Work on your own branch, not on `main`, and open a pull request whose title names the board task id (for example "Board task t04: add manufacturing steps").
- Before opening the pull request, start the app and build at least one brief for a Chicago business and one for a suburban business, and say in the pull request what you checked.
- Keep the owner-facing text plain: no jargon, no legal advice, and the "verify before acting" notice stays.
