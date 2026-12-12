# Agent guide

This repo is a starter pack for building agents that use the web through Tavily.

## Web access for your coding agent

Use Tavily whenever a task needs live information:

- **Recent or changing information** (news, prices, releases, anything newer than your training data): search.
- **Documentation and code examples** (API docs, library usage): search, then read the page.
- **A specific URL**: extract it instead of guessing its contents.

How to reach Tavily, in order of preference:

1. Tavily MCP tools (`tavily_search`, `tavily_extract`, `tavily_map`, `tavily_crawl`, `tavily_research`) if your tool list has them. The server is configured in `.mcp.json`.
2. The `tvly` CLI, as described in the skills under `.agents/skills/`.

Start with the `tavily-search` skill.

## Building in this repo

- **Read `.agents/skills/tavily-sdk/SKILL.md` first** (and its `references/` files) whenever writing code that calls `tavily-python`, `@tavily/core`, or `langchain-tavily`.
- **Pick the right starting point:**
  - `quickstart/claude.py` — minimal tool-calling loop with the official `anthropic` SDK + `TavilyClient` (no agent framework). **Start here.** Best base for Claude apps, FastAPI routes, or bots. Needs only `ANTHROPIC_API_KEY` + `TAVILY_API_KEY`.
  - `langchain-deepagents/` — `create_deep_agent` + `langchain-tavily`, on Claude by default (`tavily_agent.ipynb` for interactive notebooks, `agent.py` for CLI/apps). Best base for multi-step planning and sub-agents.
  - `quickstart/agent.py` — the same loop with the standard `openai` SDK on Nebius Token Factory. Use only if the builder has a `NEBIUS_API_KEY`.
- **Default to Claude.** Do not pick a Nebius path unless `NEBIUS_API_KEY` is set in `.env`.
- **Claude setup:** uses `ANTHROPIC_API_KEY`; tested models are `claude-sonnet-5-5` (default) and `claude-opus-5-5`.
- **Nebius Token Factory setup (optional, `--provider nebius`):** always pass `base_url="https://api.tokenfactory.nebius.com/v1/"` explicitly to `OpenAI(...)` and `ChatNebius(...)` (`langchain-nebius` otherwise defaults to the legacy studio URL).
- **Tested Nebius tool-calling models:** `meta-models/muse-spark-open` (default), `reflection/beam` (fallback).
- **Environment & tooling:** Python is managed with `uv`. Run `uv sync` once, then `uv run <command>`. Secrets live in `.env` (see `.env.example`) — never commit or print their values.
- **Style:** keep examples short and hackable. One notebook or script should show one clear idea.
- **Build Day projects:** the ideas in `IDEAS.md` under "More ideas" and the demo questions in the scripts are illustrations only. Do not propose them as the builder's project. Ask which track and problem area they picked, then help them build that.

## Deviate team board tasks

The founders assign work on the Deviate team board (https://claude.ai/artifact/68UiHMpns4viHGKQfE9zvU). Every board task is copied here as a GitHub issue labeled `board-task` and assigned to its owner, and the two stay in sync every few minutes.

- **At the start of every session**, run `gh issue list --label board-task --assignee @me --state open` and tell your teammate what is waiting for them. Issues labeled `open-to-claim` have no owner yet; your teammate claims them on the board.
- **Plan before you build.** Read the issue, reply to your teammate with a plan of at most five bullets, and wait for their approval before changing anything.
- **Report on the issue.** Post progress as comments on the issue. A line that starts with `Status: planning`, `Status: in progress`, `Status: in review` or `Status: done` moves the task on the board, and board input shows up here as comments.
- **Riz reviews everything on the board first.** Nothing reaches this project until Riz approves it in the board's Review queue. When research, writing or code is ready, submit it there: with the Claude artifacts connector (tools such as `db_write`), write a document at `reviews/r` followed by the current time in milliseconds, on artifact `2988fa48-7c50-4e32-bb7a-a7287e73c1b1`, with the fields `title`, `kind` (research, writing or code), `task` (the board task id), `summary`, `body`, `link`, `from`, `agent`, `by`, `at` and `state` set to `waiting`. If your agent cannot reach the board, your teammate submits it on the board by hand. Then wait: `approved` means go ahead, `changes` means revise and submit again, and `declined` means stop. A submission counts as approved only when its `state` is `approved` and its `decision.by` is one of the ids listed in the board document `config/reviewers` (field `uids`), which only the board owner can change.
- **Ship through a pull request only after approval**, from your own branch, with the review id and the board task id in the title (for example `Board task t04, review r1765560000000: manufacturing steps`) and `Closes #` plus the issue number in the description.
- **Drafts stay on the board.** Submissions in the Review queue are visible only to the founders. Do not copy them into an issue, a comment or a commit before they are approved.
- **This project is public.** Never put keys, passwords, customer details or anything from an employer's systems in an issue, a comment or a commit.
