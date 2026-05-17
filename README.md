# Todo App (Streamlit + Render Postgres)

A minimal multi-user todo app with email/password login. Built with Streamlit and Postgres, deployed on Render with auto-deploy from GitHub.

## Stack

- **UI**: Streamlit
- **DB**: Render Postgres
- **Auth**: email + password, hashed with bcrypt
- **Deploy**: Render, auto-deploy from GitHub

## Project layout

```
app.py                      # Streamlit UI: auth + Todos/Chat tabs
auth.py                     # signup / login (bcrypt)
todos.py                    # todo CRUD
db.py                       # Postgres connection helper (reads DATABASE_URL)
init_db.py                  # creates tables; runs as part of Render's build command
chat.py                     # Chat tab: OpenAI gpt-4o-mini + tool calls
mcp_bridge.py               # MCP <-> OpenAI tool-call adapter
mcp_servers/
  todos_server.py           # FastMCP server exposing todo-read tools
requirements.txt
.python-version             # Render Python pin (3.11.9)
```

## Architecture

### Phase 1 — chat tab backed by a local MCP server

```mermaid
flowchart LR
    subgraph Browser
        U[User]
    end

    subgraph Render["Render web service (single process)"]
        S[Streamlit app.py]
        T[Todos tab<br/>todos.py]
        C[Chat tab<br/>chat.py]
        B[MCP Bridge<br/>mcp_bridge.py]
        M[Todos MCP server<br/>mcp_servers/todos_server.py<br/>stdio subprocess]
    end

    O[(OpenAI API<br/>gpt-4o-mini)]
    DB[(Postgres<br/>users, todos)]

    U <-->|HTTPS| S
    S --> T
    S --> C
    T -->|SQL| DB
    C -->|chat + tools| O
    C --> B
    B <-->|stdio JSON-RPC| M
    M -->|SQL scoped to user_id| DB
    O -.tool_calls.-> B
```

**Flow per chat message:**
1. User types in the Chat tab. `chat.py` sends the conversation + tool definitions to OpenAI.
2. If OpenAI emits `tool_calls`, the bridge dispatches each call to the matching MCP server over stdio.
3. The MCP server queries Postgres scoped to the logged-in user and returns JSON.
4. Tool results are appended to the conversation; OpenAI is called again. Loop continues (up to 5 hops) until OpenAI returns plain text.

**Why MCP for a single app?**
Same boilerplate works for the Phase 2 Jira integration with no chat-side changes — just register another server with the bridge.

### Phase 2 — adding Atlassian's remote Jira MCP (planned)

```mermaid
flowchart LR
    C[Chat tab] --> B[MCP Bridge]
    B <-->|stdio| TM[Todos MCP<br/>local subprocess]
    B <-->|HTTPS + OAuth| JM[mcp.atlassian.com<br/>Atlassian-hosted]
    TM --> DB[(Postgres)]
    JM --> JIRA[(Jira Cloud)]
```

Bridge gains an HTTP+OAuth transport. User signs in to Atlassian once; refresh token stored encrypted in `users` row. Chat gains tools like `list_issues`, `get_issue`, etc., and can answer "what should I work on today?" by combining todos + Jira data.

## Run locally

1. Install Postgres locally and create a database:
   ```bash
   createdb todoapp
   ```
2. Copy `.env.example` to `.env` and set `DATABASE_URL` to your local Postgres URL.
3. Install deps and initialize schema:
   ```bash
   pip install -r requirements.txt
   python init_db.py
   ```
4. Run the app:
   ```bash
   streamlit run app.py
   ```

## Deploy to Render with GitHub auto-deploy

### One-time setup

1. **Push this repo to GitHub.**
2. **Create a Render Postgres database**:
   - Dashboard → **New +** → **Postgres**. Pick a region and the Free plan.
   - Note: Render's free Postgres expires after ~30 days. For longer-lived free Postgres, use [Neon](https://neon.tech).
3. **Create a Render web service**:
   - Dashboard → **New +** → **Web Service** → connect this repo.
   - **Region**: same as the database.
   - **Runtime**: Python 3.
   - **Build Command**: `pip install -r requirements.txt && python init_db.py`
   - **Start Command**: `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true --server.enableCORS=false --server.enableXsrfProtection=false`
   - **Instance Type**: Free.
4. **Environment variables** (web service → Environment tab):
   - `DATABASE_URL`: click **Add from Database** to link the Postgres you created (auto-fills the internal URL).
   - `OPENAI_API_KEY`: your OpenAI key.
5. Click **Create Web Service**. The first build runs `init_db.py` to create tables.

### After setup

Every push to `main` triggers a Render build + deploy. Tail logs from the service's **Logs** tab.

## Notes

- The app reads `DATABASE_URL` and `OPENAI_API_KEY` from the environment. Render injects these; locally they come from `.env`.
- Render ignores `runtime.txt` (a Heroku convention) — Python version is pinned in `.python-version`.
- Render's free web tier sleeps after 15 min idle; first hit after sleep is a ~30s cold start.
- Some Postgres providers (e.g. Heroku) use the `postgres://` URL scheme; psycopg2 needs `postgresql://`. `db.py` rewrites this automatically.
- This is a POC. For production you'd want CSRF protection, rate limiting on login, email verification, and session tokens stored server-side.
