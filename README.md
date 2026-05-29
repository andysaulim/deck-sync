# DECK

A personal work dashboard — projects, next steps, files, chats, and GitHub repos
in one place. This repo hosts the **public shell** of the dashboard.

## What's in this repo

- **`index.html`** — the dashboard. It contains **no data**. It's an empty shell that
  loads my board live from a private backend once I enter my secret in Settings.

That's deliberate: my real board (project names, notes, chat links) never lives in
this public file. It only ever exists in the backend and in my own browser after I
authenticate. A random visitor sees an empty dashboard.

## Publish it (one time)

1. This repo already holds `index.html`.
2. **Settings → Pages → Build and deployment → Source: Deploy from a branch →
   Branch: `main` / `/ (root)` → Save.**
3. Wait ~1 minute. It goes live at **https://andysaulim.github.io/deck/**.

## First use

1. Open the live URL.
2. **Settings** (gear, bottom-left) → paste:
   - **Backend URL** — the Google Apps Script `/exec` URL
   - **Shared secret** — the same secret used everywhere
3. **Save & connect → Test.** Green badge = connected. The board loads and persists.

> The page is empty until my board is in the backend. To put it there the first time,
> I open the full `deck.html` locally, connect the same backend (which pushes the
> current board up), then this hosted page pulls it down. After that they stay in sync.

## The other pieces (not in this repo)

- **`deck_backend.gs`** — the free Google Apps Script backend everything reads/writes.
- **`deck_sync.py` + `deck-sync.yml`** — daily job that pulls my GitHub repos into the
  board (lives in a separate `deck-sync` repo).
- **`deck_log_mcp.py`** — MCP tool to log work to the board from any Claude session
  ("log this to my deck").
- **`deck.html`** — the full dashboard I work in locally (kept off public GitHub
  because it has my data baked in).

## Security

The backend URL **and** the secret together are the keys to the board. Never commit the
secret to this repo or any other. It lives only in my browser (Settings) and as an
encrypted GitHub Actions secret for the sync job.
