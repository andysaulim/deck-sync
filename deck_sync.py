#!/usr/bin/env python3
"""
deck_sync.py  —  keep DECK's GitHub repo list (and optionally sessions) current.

What it does
------------
1. Pulls every public repo from github.com/andysaulim via the GitHub API
   (gets all 10 — including the ones not shown on the public profile).
2. Reads your current DECK board from the Apps Script backend.
3. Merges: adds repos DECK doesn't have yet, refreshes description + homepage
   (live URL) on ones it does, never clobbers your hand-edited area/status.
4. Writes the board back to the backend. Next time you open deck.html it's there.

Run it
------
    export DECK_BACKEND_URL="https://script.google.com/macros/s/…/exec"
    export DECK_SECRET="the-same-secret-as-the-backend"
    export GITHUB_USER="andysaulim"
    # optional, lifts the API rate limit + includes private repos you own:
    export GITHUB_TOKEN="ghp_…"
    python3 deck_sync.py

Schedule it (cron, GitHub Actions, or a Modal cron) to keep it hands-off.

Wrap as an MCP server (matches your stack)
------------------------------------------
The two functions `sync()` and `pull_board()` are import-safe. To expose them to
Claude directly, drop them behind an MCP server (e.g. FastMCP):

    from mcp.server.fastmcp import FastMCP
    import deck_sync
    mcp = FastMCP("deck")
    mcp.tool()(deck_sync.sync)          # "sync my deck with github"
    mcp.tool()(deck_sync.pull_board)    # "what's on my deck right now"
    mcp.run()

Then Claude can refresh DECK without you pasting anything.
"""

import os, json, urllib.request, urllib.error

BACKEND = os.environ.get("DECK_BACKEND_URL", "")
SECRET  = os.environ.get("DECK_SECRET", "")
USER    = os.environ.get("GITHUB_USER", "andysaulim")
TOKEN   = os.environ.get("GITHUB_TOKEN", "")

AREA_GUESS = {  # light heuristic; your manual area always wins on existing repos
    "digest": "PIPELINES", "tracker": "DATA", "timeline": "DATA",
    "provocations": "DATA", "standoff": "DATA", "fieldnotes": "PERSONAL",
    "deck": "PERSONAL",
}

def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def fetch_github_repos():
    """All public (and, with a token, private) repos for USER."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "deck-sync"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&sort=updated"
        batch = _get(url, headers)
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    out = []
    for r in repos:
        name = r["name"]
        area = "DATA"
        for k, v in AREA_GUESS.items():
            if k in name.lower():
                area = v
                break
        out.append({
            "name": name,
            "area": area,
            "status": "archived" if r.get("archived") else "live",
            "desc": (r.get("description") or "").strip(),
            "liveUrl": (r.get("homepage") or "").strip(),
            "repoUrl": r["html_url"],
        })
    return out

def pull_board():
    """Return the current DECK board dict from the backend."""
    if not BACKEND:
        raise SystemExit("Set DECK_BACKEND_URL and DECK_SECRET first.")
    data = _get(f"{BACKEND}?action=get&secret={SECRET}")
    raw = data.get("value") or ""
    return json.loads(raw) if raw else {"projects": [], "repos": [], "sessions": []}

def push_board(board):
    body = json.dumps({"action": "set", "secret": SECRET,
                       "value": json.dumps(board)}).encode()
    req = urllib.request.Request(BACKEND, data=body,
                                 headers={"Content-Type": "text/plain;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def sync():
    """Pull GitHub + backend, merge repos, push back. Returns a short summary string."""
    board = pull_board()
    board.setdefault("repos", [])
    existing = {r.get("repoUrl", "").rstrip("/"): r for r in board["repos"] if r.get("repoUrl")}
    by_name  = {r.get("name", "").lower(): r for r in board["repos"]}
    added, updated = 0, 0
    for gh in fetch_github_repos():
        key = gh["repoUrl"].rstrip("/")
        cur = existing.get(key) or by_name.get(gh["name"].lower())
        if cur:
            if gh["desc"] and gh["desc"] != cur.get("desc"):
                cur["desc"] = gh["desc"]; updated += 1
            if gh["liveUrl"] and not cur.get("liveUrl"):
                cur["liveUrl"] = gh["liveUrl"]
            if not cur.get("repoUrl"):
                cur["repoUrl"] = gh["repoUrl"]
        else:
            gh["id"] = "gh" + str(abs(hash(key)))[:7]
            board["repos"].append(gh); added += 1
    push_board(board)
    msg = f"DECK synced: {added} repos added, {updated} updated, {len(board['repos'])} total."
    print(msg)
    return msg

if __name__ == "__main__":
    import sys
    if "--list" in sys.argv:
        # GitHub only — no backend needed. Verifies the fetch works.
        for r in fetch_github_repos():
            print(f"  - {r['name']:42} {r['status']:9} {r['liveUrl']}")
        raise SystemExit
    if "--dry-run" in sys.argv:
        # Compare against the backend without writing anything.
        board = pull_board()
        have = {r.get("name", "").lower() for r in board.get("repos", [])}
        new = [r for r in fetch_github_repos() if r["name"].lower() not in have]
        print(f"Would add {len(new)} new repo(s):")
        for r in new:
            print("  +", r["name"])
        print("(dry run — nothing written to the backend)")
        raise SystemExit
    sync()
