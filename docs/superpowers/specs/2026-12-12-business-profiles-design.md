# Business profiles and provider matching (backend)

## Why
Lower the barrier to opening a food business in Cook County: show each founder the providers that fit them, at the step where they need one. Providers pay for placement; founders pay nothing.

## Goals
- Keep one profile per account.
- Pre-fill a draft profile from public web results for a business that is already open.
- Return the providers that fit a profile at a given step, each with one line on why.

## Not in this branch
Web pages, payments, provider sign-up, provider dashboards, custom scrapers, businesses other than food.

## Never
- Invent a provider, or mark one "Sponsored" that has not paid.
- Let a paid listing outrank the official step.
- Save a web-scraped draft before the owner confirms it.

## Approaches
| Approach | Trade-off |
|---|---|
| **Profile plus rules (chosen)** | Cheap, explainable, works with nothing online. Less personal. |
| Claude ranks against a scraped personality profile | More personal; costs more, hard to explain to a paying provider. |
| Live search for providers at each step | No list to maintain; cannot reliably place a sponsor. |

## Design
**Data** (`profiles.sql`, run once in the Supabase SQL Editor)
- `business_profiles`: owner (the signed-in user), business name, food type, Chicago or suburban Cook, neighborhood or town, planning or open, and three optional style answers: vibe, typical customer, price range. Each owner reads and writes only their own row.
- `providers`: name, step, website, source link, food types served, areas served (empty means all), sponsored (default no). Signed-in users can read; only the team writes, in the Supabase table editor.

**Food types:** the six Food Scout uses (restaurant or cafe, food truck, caterer, bakery, home-based cottage food, packaged food maker).

**Steps:** kitchen, insurance, food safety training, accounting, legal, real estate, equipment, point of sale, distribution, funding.

**Functions** (`profiles.py`, imported by the website like `auth.py`)
- `draft_profile(name, area)`: Tavily search, then Claude fills what the sources support, with their links. Web text is treated as data, and values outside the allowed lists are dropped.
- `save_profile(...)`, `get_profile(...)`: for the signed-in user.
- `providers_for(profile, step)`: filter by step, food type and area; sponsored first, then by name.
- `explain(profile, providers)`: one Claude call returns a line per provider. If it fails, the providers still show without the line.

**Check:** `uv run profiles.py --check` tests matching, ordering and draft validation without network or keys.

## Open points
- Accounts are labeled "LLC accounts", but a founder at the idea stage may not have an LLC yet. Profiles attach to the login, so they work either way; signup still asks for a legal name.
- The provider list starts empty until the team adds researched entries.
