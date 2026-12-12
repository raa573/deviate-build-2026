#!/usr/bin/env python3
"""Deviate board relay: mirror team board tasks to GitHub tickets and bring GitHub activity back.

The scheduled Claude run copies the board's documents (from db_list) into board/*.jsonl, then runs
this script. The script syncs GitHub through the gh command and writes updates.json: batches of
db_write operations for the Claude run to apply to the board.

    python3 relay.py            sync for real
    python3 relay.py --dry-run  print the GitHub actions it would take and change nothing
"""

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = "raa573/deviate-build-2026"
BOARD_URL = "https://claude.ai/artifact/68UiHMpns4viHGKQfE9zvU"
HERE = Path(__file__).parent
SNAP = HERE / "board"
STATE = HERE / "state.json"
OUT = HERE / "updates.json"
LOG = HERE / "relay.log"
# The only board collections the relay reads. "mail" and "reviews" are private to the founders
# and must never be copied to GitHub, because the GitHub project is public.
COLLECTIONS = ("tasks", "progress", "people", "input")
assert not {"mail", "reviews"} & set(COLLECTIONS)

TASK_MARK = re.compile(r"<!-- board-relay:(t[\w.-]+) -->")
RELAY_MARK = "<!-- board-relay-comment -->"
STATUS_RE = re.compile(r"^\W*status:\s*(planning|in progress|doing|in review|review|done|open)\b", re.I | re.M)
STATUS_MAP = {"planning": "planning", "in progress": "doing", "doing": "doing", "in review": "review",
              "review": "review", "done": "done", "open": "open"}
LABELS = {"board-task": ("0b0b0b", "Task from the Deviate team board"),
          "open-to-claim": ("b8f5d0", "Board task with no owner yet")}
AGENT_STEPS = """### For your coding agent
1. Plan first: send your teammate a plan of at most five bullets and wait for their approval before changing anything.
2. Post progress as comments on this ticket. A line that starts with `Status: planning`, `Status: in progress`, `Status: in review` or `Status: done` moves the task on the team board.
3. Submit finished research, writing or code to the Review queue on the team board and wait until Riz approves it there. Drafts stay on the board: do not post them here before approval.
4. Only after approval, put code on a new branch and open a pull request whose title names the review id and `Board task {tid}`, and whose description says `Closes #` followed by this ticket's number.
5. Never commit keys, passwords or `.env` files.

Comments here are copied to the team board within a few minutes, and input posted on the board is copied here."""

DRY = "--dry-run" in sys.argv
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
actions: list[str] = []


def gh(args, stdin=None):
    p = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:2])} failed: {p.stderr.strip()[:400]}")
    return p.stdout


def gh_write(desc, args, stdin=None):
    actions.append(desc)
    return "" if DRY else gh(args, stdin)


def load(col):
    docs = {}
    for line in (SNAP / f"{col}.jsonl").read_text().splitlines():
        line = line.strip()
        if line.startswith("{"):
            d = json.loads(line)
            docs[d["id"]] = {"data": d.get("data") or {}, "version": d.get("version")}
    return docs


def issue_body(tid, t, person, login, assignee):
    if person:
        who = f"Owner: {person.get('name', 'a teammate')}"
        who += f" (@{login})" if login else " (no GitHub username on the board yet)"
    else:
        who = "Open: anyone on the team can claim it on the board"
    parts = [f"<!-- board-relay:{tid} -->",
             f"**Board task {tid}** · {who} · Priority: {t.get('priority') or 'normal'} · Area: {t.get('area') or 'none'}",
             f"Posted on the [Deviate team board]({BOARD_URL}). Change the task there: edits made to this ticket are replaced."]
    if (t.get("description") or "").strip():
        parts.append("### What to do\n" + t["description"].strip())
    if (t.get("doneWhen") or "").strip():
        parts.append("### Done when\n" + t["doneWhen"].strip())
    if str(t.get("link") or "").startswith("https://"):
        parts.append("### Related link\n" + t["link"])
    parts.append(AGENT_STEPS.format(tid=tid))
    if login and not assignee:
        parts.append(f"@{login}, this ticket cannot be assigned to you until Riz adds you as a collaborator on the project.")
    return "\n\n".join(parts)


def norm(s):
    return (s or "").replace("\r\n", "\n").strip()


def main():
    for col in COLLECTIONS:
        f = SNAP / f"{col}.jsonl"
        if not f.exists() or time.time() - f.stat().st_mtime > 600:
            sys.exit(f"Board snapshot {col}.jsonl is missing or older than 10 minutes, so nothing was synced.")
    tasks, progress, people, inputs = (load(c) for c in COLLECTIONS)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    st_issue = state.setdefault("issues", {})
    st_board = state.setdefault("board_status", {})
    st_gh = state.setdefault("issue_state", {})
    relayed = set(state.get("relayed_input", []))
    if not tasks and len(st_issue) > 2:
        sys.exit("The board snapshot has no tasks, so no tickets were closed. Check the board before the next run.")

    if not state.get("labels_ready") and not DRY:
        for name, (color, desc) in LABELS.items():
            gh(["label", "create", name, "-R", REPO, "--color", color, "--description", desc, "--force"])
        state["labels_ready"] = True

    assignable = {a.lower() for a in json.loads(gh(["api", f"repos/{REPO}/assignees", "--jq", "[.[].login]"]))}
    login_person = {}
    for pid, p in people.items():
        g = (p["data"].get("github") or "").strip().lower()
        if g:
            login_person[g] = pid
    issues = json.loads(gh(["issue", "list", "-R", REPO, "--label", "board-task", "--state", "all", "--limit", "300",
                            "--json", "number,state,title,body,assignees,labels,url"]))
    by_num = {i["number"]: i for i in issues}
    for i in issues:
        m = TASK_MARK.search(i.get("body") or "")
        if m and m.group(1) not in st_issue:
            st_issue[m.group(1)] = i["number"]

    want_status, state_status, input_ops, task_ops = {}, {}, [], []

    def status_of(tid):
        return (progress.get(tid, {}).get("data") or {}).get("status") or "open"

    def owner_of(tid):
        return tasks[tid]["data"].get("owner") or (progress.get(tid, {}).get("data") or {}).get("claimedBy") or ""

    def add_input(doc_id, tid, person, text, at):
        if doc_id in inputs:
            return False
        inputs[doc_id] = {"data": {}, "version": None}
        input_ops.append({"op": "set", "path": f"input/{doc_id}",
                          "data": {"task": tid, "by": "", "person": person, "text": text[:1000], "at": at, "source": "github"}})
        return True

    # Board tasks -> GitHub tickets
    for tid in sorted(tasks):
        t = tasks[tid]["data"]
        status, owner = status_of(tid), owner_of(tid)
        person = people.get(owner, {}).get("data", {}) if owner else {}
        login = (person.get("github") or "").strip()
        assignee = login if login.lower() in assignable else ""
        title = f"[{tid}] {(t.get('title') or '').strip()}"
        body = issue_body(tid, t, person, login, assignee)
        num = st_issue.get(tid)
        if num and num not in by_num:
            num = None
        if not num:
            if status == "done":
                continue
            args = ["issue", "create", "-R", REPO, "--title", title, "--body-file", "-", "--label", "board-task"]
            if not owner:
                args += ["--label", "open-to-claim"]
            if assignee:
                args += ["--assignee", assignee]
            out = gh_write(f"create ticket for {tid}" + (f", assigned to @{assignee}" if assignee else ""), args, body)
            if DRY:
                continue
            url = out.strip().splitlines()[-1]
            num = int(url.rstrip("/").rsplit("/", 1)[1])
            st_issue[tid], st_gh[tid], st_board[tid] = num, "OPEN", status
            if t.get("issue") != url:
                task_ops.append({"op": "merge", "path": f"tasks/{tid}", "data": {"issue": url, "issueNumber": num},
                                 "ifVersion": tasks[tid]["version"]})
            continue

        iss = by_num[num]
        edit, stdin = [], None
        if iss["title"] != title:
            edit += ["--title", title]
        if norm(iss.get("body")) != norm(body):
            edit += ["--body-file", "-"]
            stdin = body
        current = {a["login"].lower() for a in iss.get("assignees") or []}
        if assignee and assignee.lower() not in current:
            edit += ["--add-assignee", assignee]
        for a in current - ({assignee.lower()} if assignee else set()):
            edit += ["--remove-assignee", a]
        labels = {lb["name"] for lb in iss.get("labels") or []}
        if not owner and "open-to-claim" not in labels:
            edit += ["--add-label", "open-to-claim"]
        if owner and "open-to-claim" in labels:
            edit += ["--remove-label", "open-to-claim"]
        if edit:
            gh_write(f"update ticket #{num} for {tid}", ["issue", "edit", str(num), "-R", REPO, *edit], stdin)

        gh_state = iss["state"]
        implied = "CLOSED" if status == "done" else "OPEN"
        board_changed = st_board.get(tid) != status
        if gh_state != implied:
            if board_changed or st_gh.get(tid) == gh_state:
                verb = "close" if implied == "CLOSED" else "reopen"
                gh_write(f"{verb} ticket #{num} for {tid}", ["issue", verb, str(num), "-R", REPO])
                gh_state = implied
            else:
                state_status[tid] = "done" if gh_state == "CLOSED" else "doing"
                add_input(f"gh-state-{num}-{gh_state.lower()}-{NOW[:16].replace(':', '')}", tid, "",
                          f"Ticket #{num} was {'closed' if gh_state == 'CLOSED' else 'reopened'} on GitHub.", NOW)
        st_gh[tid], st_board[tid] = gh_state, status
        if t.get("issue") != iss["url"]:
            task_ops.append({"op": "merge", "path": f"tasks/{tid}", "data": {"issue": iss["url"], "issueNumber": num},
                             "ifVersion": tasks[tid]["version"]})

    # Tasks removed from the board -> close their tickets
    for tid in [k for k in st_issue if k not in tasks]:
        num = st_issue[tid]
        if num in by_num and by_num[num]["state"] == "OPEN":
            gh_write(f"comment on ticket #{num}", ["issue", "comment", str(num), "-R", REPO, "--body-file", "-"],
                     f"{RELAY_MARK}\nThis task was removed from the team board, so this ticket is closed.")
            gh_write(f"close ticket #{num} (task {tid} removed)", ["issue", "close", str(num), "-R", REPO])
        if not DRY:
            st_issue.pop(tid, None)
            st_board.pop(tid, None)
            st_gh.pop(tid, None)

    num_task = {n: t for t, n in st_issue.items()}

    # Board input -> ticket comments
    for iid, doc in sorted(inputs.items(), key=lambda kv: str(kv[1]["data"].get("at", ""))):
        d = doc["data"]
        if not d or d.get("source") == "github" or iid in relayed:
            continue
        num = st_issue.get(d.get("task"))
        if not num:
            continue
        name = people.get(d.get("person") or "", {}).get("data", {}).get("name") or "A teammate"
        gh_write(f"copy board input {iid} to ticket #{num}",
                 ["issue", "comment", str(num), "-R", REPO, "--body-file", "-"],
                 f"{RELAY_MARK}\n**Board input from {name}:**\n\n{d.get('text', '')}")
        relayed.add(iid)

    # Ticket comments -> board input (and Status: lines -> board status)
    since = state.get("comments_since", "2026-12-12T00:00:00Z")
    raw = gh(["api", f"repos/{REPO}/issues/comments?since={since}&per_page=100", "--paginate", "--jq",
              ".[] | {id, body, issue_url, user: .user.login, created_at}"])
    for line in raw.splitlines():
        c = json.loads(line)
        tid = num_task.get(int(c["issue_url"].rstrip("/").rsplit("/", 1)[1]))
        body = c.get("body") or ""
        author = login_person.get(c["user"].lower())
        # The project is public, so only comments from a teammate's GitHub account reach the board.
        if not tid or tid not in tasks or RELAY_MARK in body or not author:
            continue
        if add_input(f"gh-c{c['id']}", tid, author,
                     f"On GitHub, @{c['user']}: {body.strip()}", c["created_at"]):
            m = STATUS_RE.search(body)
            # Only the task's owner, or Bryce as the board's owner, can move a task by comment.
            if m and author in (owner_of(tid), "bryce"):
                want_status[tid] = STATUS_MAP[m.group(1).lower()]

    # Pull requests that name a board task or close its ticket
    prs = json.loads(gh(["pr", "list", "-R", REPO, "--state", "all", "--limit", "60",
                         "--json", "number,title,body,url,state,author"]))
    for pr in prs:
        text = f"{pr['title']}\n{pr.get('body') or ''}"
        tids = {m for m in re.findall(r"[Bb]oard task (t[\w.-]+)", text) if m in tasks}
        for n in re.findall(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", text, re.I):
            if int(n) in num_task and num_task[int(n)] in tasks:
                tids.add(num_task[int(n)])
        login = (pr.get("author") or {}).get("login") or ""
        if login.lower() not in login_person:
            continue  # pull requests from outside the team never reach the board
        for tid in tids:
            if add_input(f"gh-pr{pr['number']}-{tid}-open", tid, login_person.get(login.lower(), ""),
                         f"Pull request #{pr['number']} opened by @{login}: {pr['title']} {pr['url']}", NOW):
                if status_of(tid) in ("open", "planning", "doing") and tid not in want_status:
                    want_status[tid] = "review"
            if pr["state"] == "MERGED":
                add_input(f"gh-pr{pr['number']}-{tid}-merged", tid, "", f"Pull request #{pr['number']} was merged.", NOW)

    # A ticket closed or reopened on GitHub is the latest word, so it beats older Status: comments.
    want_status.update(state_status)
    progress_ops = []
    for tid, s in want_status.items():
        if s == status_of(tid):
            continue
        data = {"status": s, "updatedAt": NOW, "updatedBy": "github-relay"}
        if tid in progress:
            progress_ops.append({"op": "merge", "path": f"progress/{tid}", "data": data, "ifVersion": progress[tid]["version"]})
        else:
            progress_ops.append({"op": "set", "path": f"progress/{tid}", "data": data})

    ops = input_ops + task_ops + progress_ops
    batches = [ops[i:i + 40] for i in range(0, len(ops), 40)]
    summary = (f"{len(actions)} GitHub actions, {len(input_ops)} new board input, "
               f"{len(progress_ops)} status changes, {len(task_ops)} ticket links")
    if DRY:
        print("DRY RUN, nothing changed.\n" + "\n".join(actions) + f"\n{summary}")
        for op in input_ops + progress_ops:
            print("  board:", op["path"], str(op["data"].get("text") or op["data"].get("status"))[:90].replace("\n", " "))
        return
    state["relayed_input"] = sorted(relayed)
    state["comments_since"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 3600))
    STATE.write_text(json.dumps(state, indent=1))
    OUT.write_text(json.dumps({"batches": batches, "summary": summary}, indent=1))
    with LOG.open("a") as f:
        f.write(f"{NOW} {summary}\n" + "".join(f"    {a}\n" for a in actions))
    print(summary)
    print(f"Apply {len(batches)} db_write batch(es) from {OUT}")


if __name__ == "__main__":
    main()
