# NBA Ingestion Service

Ingests NBA data (teams, players/rosters, schedules, box scores, derived player
season averages, and standings) into PostgreSQL using SQLAlchemy 2, Alembic,
and APScheduler 3. Injury/availability data is intentionally excluded.

## How it works

```text
main.py           ──> cli/{parser,application,commands} ──> NbaService ──> jobs/services ──> PostgreSQL
scheduler_main.py ──> NbaService ──> SchedulerService   ──> same jobs (schedules from job_schedules)
```

- **One-shot CLI (`main.py`):** handles migrations (`db upgrade`), manual syncs, JSON queries, and schedule administration. `main.py scheduler start` also remains available as a manual route to the scheduler.
- **Scheduler (`scheduler_main.py`):** the deployed Docker worker. Runs Alembic migrations on startup, acquires a PostgreSQL advisory lock so only one scheduler runs at a time, and polls `job_schedules` every 15s for changes (no restart needed).
- **Idempotency:** all syncs use PostgreSQL upserts. Player season averages are recalculated from per-game box scores; standings store the latest snapshot only.
- **Exit codes:** `0` success, `1` runtime/unexpected error, `2` validation/usage error, `130` interrupted.

## Quick start (Docker Compose)

From the repository root:

```zsh
cp .env.example .env
docker compose up -d --build
```

If port `5432` is already in use, change `POSTGRES_PORT` in `.env` (for example `5433`) before starting.

To load initial data immediately instead of waiting for cron runs:

```zsh
docker compose exec ingestion-scheduler python main.py setup
```

`setup` loads teams plus rosters, schedule, box scores, and standings for the current and previous seasons. Add `--seasons 2026-27` to limit it.

Check status and logs:

```zsh
docker compose ps
docker compose logs -f ingestion-scheduler
```

Stop with `docker compose down` (keeps the PostgreSQL volume).

## Common commands

Run inside the running container with `docker compose exec` (or use `docker compose run --rm` if the container is stopped):

```zsh
# Sync data (hits live NBA Stats API except `teams`, which is bundled)
docker compose exec ingestion-scheduler python main.py sync season --season 2026-27
docker compose exec ingestion-scheduler python main.py sync <teams|rosters|schedule|box-scores|standings> [--season 2026-27]

# Query stored PostgreSQL data (outputs JSON)
docker compose exec ingestion-scheduler python main.py query teams
docker compose exec ingestion-scheduler python main.py query players [--team-id 1610612738] [--season 2026-27]
docker compose exec ingestion-scheduler python main.py query games [--season 2026-27]
docker compose exec ingestion-scheduler python main.py query standings [--season 2026-27]
docker compose exec ingestion-scheduler python main.py query player-stats [--season 2026-27]
docker compose exec ingestion-scheduler python main.py query runs

# Manage cron schedules (reloaded automatically every 15s)
docker compose exec ingestion-scheduler python main.py jobs list
docker compose exec ingestion-scheduler python main.py jobs set sync-box-scores --cron "*/15 1-5 * * *" --timezone America/New_York
docker compose exec ingestion-scheduler python main.py jobs disable sync-rosters
docker compose exec ingestion-scheduler python main.py jobs enable sync-rosters
```

## Default schedules

Configured in `America/New_York` (five-field cron format):

| Job | Cron | What it syncs |
|---|---|---|
| `sync-teams` | `0 5 * * 1` | Static NBA team catalog (weekly) |
| `sync-rosters` | `30 5 * * *` | Current-season players and rosters (daily) |
| `sync-schedule` | `0 6 * * *` | Current-season game schedule/results (daily) |
| `sync-box-scores` | `*/30 1-5 * * *` | Current-season team/player box scores and averages |
| `sync-standings` | `15 7 * * *` | Current-season standings (daily) |

Schedules do not run on container startup; APScheduler waits for the next cron match. `sync-box-scores` ensures teams and schedules exist first if those tables are empty.

## Local development

Targets **Python 3.12+**. From `ingestion/ingestion-service/`:

```zsh
pip install -r requirements-dev.txt
python main.py db upgrade
python -m mypy cli clients database domain jobs services main.py scheduler_main.py scheduler_service.py settings.py
```

### Notes

- **Private root CA (optional):** if HTTPS requests to NBA Stats are intercepted on your network, put approved PEM `*.crt` files in repo-root `.certs/` and rebuild (`docker compose up -d --build`). TLS verification stays enabled.
- **Unofficial data source:** `nba_api` calls unofficial NBA Stats endpoints that may throttle or change.
