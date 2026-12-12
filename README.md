# deviate-build-2026

**Deviate** is a free website that walks anyone in Cook County, step by step, from a food business idea to opening day. It covers restaurants, food trucks, caterers, bakeries, home-based cottage food sellers and packaged food makers.

```bash
uv sync
cp .env.example .env    # paste your Anthropic and Tavily keys
uv run uvicorn deviate.app:app --reload    # open http://127.0.0.1:8000
uv run python -m pytest                    # data checks, no keys needed
```

**The journey:** describe your idea in your own words → answer one question at a time → see how many sales a day it takes to pay yourself → walk through your steps in order.

| File | What it does |
|---|---|
| `deviate/plan.json` | The decision tree (`questions`) and every step (`steps`): office, fee, form, local help and official source. Edit this to change either one. |
| `deviate/app.py` | Builds each plan. Uses Claude and Tavily to re-check fees, find providers and answer questions. |
| `deviate/static/index.html` | The whole website |
| `deviate/accounts.py` | Optional sign-in, saved business and listed providers, using `auth.py` and `profiles.py` |
| `main-street-scout/scout.py` | Food Scout, which writes the market research step |
| `deviate/tracking.py` | Counts visits, plans and provider clicks without names, and saves a founder's request to be introduced to a provider. Run `tracking.sql` once in the Supabase SQL Editor first |
| `report.py` | Prints the numbers to bring to a provider: founders, plans, and each provider's views, clicks and introduction requests. `uv run report.py` |

**How the tree branches:** a question appears only when its `when` rule matches earlier answers. A step's `variants` work the same way, and can change its details or `skip` it.

**The rule for fees:** a fee goes in `plan.json` only with a link to the official page that states it. If we can't confirm one, leave `min` and `max` as `null` and say so in the label. Update `checked` after re-checking the sources.

**Hosting:** Vercel runs the site from `main` using `vercel.json` and `[tool.vercel]` in `pyproject.toml`. It needs `ANTHROPIC_API_KEY`, `TAVILY_API_KEY`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`. Add `SUPABASE_SECRET_KEY` to switch on counting and the "Request an introduction" button. Without it the site counts nothing and hides the button. Introduction requests hold founders' contact details, so they stay in Supabase and never go into this public project. Packages the website needs go in `dependencies`. Everything else goes in the `dev` group.

---

*The rest of this README is from the Tavily starter this project is built on.*

A minimal starter repo for building AI agents with live web access via [Tavily](https://tavily.com).

Every example runs the same agent two ways: without web access, then with Tavily search and extract tools wired in. The whole point is to give you a clean base you can clone, run in two minutes, and fork into whatever you're building.

## Setup (10 minutes)

You need two keys and [uv](https://docs.astral.sh/uv/).

1. **Claude API key:** create one in the [Anthropic Console](https://console.anthropic.com/) → `ANTHROPIC_API_KEY`. At a Build Day, claim your event credits first with the link your host shares, then create the key in that same Console organization.
2. **Tavily API key:** sign up free at [app.tavily.com](https://app.tavily.com/) → `TAVILY_API_KEY`. At a Build Day, redeem the event code your host gives you for extra credits.
3. **Claude Code + the Tavily plugin** (optional, recommended): inside a Claude Code session run `/plugin install tavily --marketplace tavily-ai/skills`.
4. **Clone and install:**

   ```bash
   git clone https://github.com/raa573/deviate-build-2026
   cd deviate-build-2026
   uv sync
   cp .env.example .env    # paste both keys
   ```

5. **Smoke test:** you should see a cited answer.

   ```bash
   uv run quickstart/claude.py "What shipped in AI this week?"
   ```

No Claude credits yet? One working key per team is enough: pair with a teammate and tell your host.

`quickstart/claude.py`, the Deep Agents script and the notebook all run on Claude with just those two keys. Prefer [Nebius Token Factory](https://tokenfactory.nebius.com/)? Add `NEBIUS_API_KEY` and use `quickstart/agent.py` (Nebius only) or `--provider nebius`.

## Where to start

| Folder / File | What's inside | Best for |
|---|---|---|
| [`quickstart/`](quickstart/) | Plain Python tool-calling loops using `anthropic` (`claude.py`) or `openai` on Nebius (`agent.py`) + `tavily-python` | Dropping into FastAPI, Slack/Discord bots, or custom scripts without an agent framework |
| [`langchain-deepagents/`](langchain-deepagents/) | Interactive Jupyter notebook (`tavily_agent.ipynb`) and CLI script (`agent.py`) built on [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) | Multi-step planning, sub-agents, and live walkthroughs |
| [`IDEAS.md`](IDEAS.md) | The Build Day challenge, three tracks with problem areas, and 6 API examples | Picking a track and scaffolding fast with your coding agent |

More to try once `.env` is ready:

```bash
# Claude + Tavily: the same question without web, then with Tavily
uv run quickstart/claude.py --compare

# LangChain Deep Agents on Claude (multi-step planning)
uv run langchain-deepagents/agent.py
uv run jupyter lab langchain-deepagents/tavily_agent.ipynb

# Nebius Token Factory + Tavily (needs NEBIUS_API_KEY)
uv run quickstart/agent.py --compare
```

## Using Tavily in your coding agent

This repo ships with [`.agents/skills/`](.agents/skills/), [`.mcp.json`](.mcp.json), [`AGENTS.md`](AGENTS.md), and [`CLAUDE.md`](CLAUDE.md), so coding agents already have Tavily SDK docs and MCP config when you open the project.

If you want Tavily set up globally across your coding agents (Claude Code, Cursor, Codex):

```bash
npx @tavily/cli init

# On a remote/SSH VM without a local browser (use SSH port forwarding or set TAVILY_API_KEY):
npx @tavily/cli init --no-browser
```

**Using Claude Code?** You can also install the official plugin directly inside a session to get the skills, hosted MCP server, and session hook together:

```text
/plugin install tavily --marketplace tavily-ai/skills
```

Or from the Anthropic marketplace: `claude plugin install tavily@claude-plugins-official`.

**Want just the skills (or ready-made workflows)?** Browse [skills.tavily.com](https://skills.tavily.com) or install from the CLI:

```bash
npx skills add tavily-ai/skills -y
npx skills add tavily-ai/official-workflows --skill tavily-competitor-analysis -y
```

## License

[MIT](LICENSE)
