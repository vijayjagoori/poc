# Todo App (Streamlit + Heroku Postgres)

A minimal multi-user todo app with email/password login. Built with Streamlit and Postgres, deployed on Heroku with auto-deploy from GitHub.

## Stack

- **UI**: Streamlit
- **DB**: Heroku Postgres
- **Auth**: email + password, hashed with bcrypt
- **Deploy**: Heroku, auto-deploy from GitHub

## Project layout

```
app.py          # Streamlit UI (auth screens + todo screens)
auth.py         # signup / login (bcrypt)
todos.py        # todo CRUD
db.py           # Postgres connection helper (reads DATABASE_URL)
init_db.py      # creates tables; runs automatically on each Heroku deploy
requirements.txt
Procfile        # web process + release process (schema init)
runtime.txt     # Python version pin
```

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

## Deploy to Heroku with GitHub auto-deploy

### One-time setup

1. **Push this repo to GitHub** (new repo, e.g. `your-user/todo-app`).
2. **Create a Heroku app** in the dashboard (or `heroku create todo-app-yourname`).
3. **Add Postgres**:
   - Dashboard: Resources tab → search "Heroku Postgres" → choose `Essential-0` plan (~$5/mo).
   - CLI: `heroku addons:create heroku-postgresql:essential-0 -a todo-app-yourname`.
   - This sets the `DATABASE_URL` config var automatically.
4. **Connect GitHub**:
   - Dashboard → Deploy tab → "Deployment method" → GitHub → connect your repo.
   - Enable **Automatic deploys** from `main` (optionally check "Wait for CI").
5. **First deploy**: click "Deploy Branch" once, or push a commit to `main`.

The `release` line in `Procfile` runs `python init_db.py` on every deploy, so the schema is created/updated automatically.

### After setup

Every push to `main` on GitHub will trigger a Heroku build + deploy. Watch logs with:

```bash
heroku logs --tail -a todo-app-yourname
```

## Notes

- The app reads `DATABASE_URL` from the environment. Heroku sets this automatically; locally it comes from `.env`.
- Heroku Postgres uses `postgres://` URL scheme; SQLAlchemy/psycopg2 need `postgresql://`. `db.py` rewrites this automatically.
- This is a POC. For production you'd want CSRF protection, rate limiting on login, email verification, and session tokens stored server-side.
