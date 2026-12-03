# NBA ingestion service

The service uses PostgreSQL, SQLAlchemy 2, Alembic migrations, and APScheduler 3.
NBA Stats access is isolated in `clients/NbaStatsClient`; services normalize and
persist provider data, and job classes add run tracking around those services.
Injury and availability data is intentionally not included.

## Structure and data flow

The service is deliberately layered. Provider-specific field names are parsed
once at the HTTP boundary into DTOs. Services work with validated records and
enums; repositories own SQL and transaction boundaries. Dictionaries are only
used inside the NBA DataFrame adapter and at SQLAlchemy's bulk-insert boundary,
where those libraries require mapping-shaped values.

```text
main.py CLI ──> NbaService ──> IngestionJob ──> domain service
                                      │               ├──> NbaStatsClient ──> provider DTO
                                      │               └──> NbaRepository ──> PostgreSQL
                                      └──> IngestionRunRepository ──> run history

SchedulerService ──> same IngestionJob objects, triggered from job_schedules
```

### Application and configuration classes

| Class | Responsibility and how it is used |
|---|---|
| `Settings` | Reads database, scheduler, and NBA request settings from environment variables and `.env`. Constructed once by `NbaService`. |
| `Database` | Owns the SQLAlchemy engine and typed session factory. Repositories share it; `NbaService.close()` disposes it. |
| `NbaService` | Composition root: constructs the client, database repositories, domain services, query service, and typed job registry. Its `setup()` does initial loads; `sync_season()` runs the one-season sync sequence. |
| `SeasonCalendar` | Computes the current NBA season and recent season labels used by setup and scheduled jobs. |
| `SchedulerService` | Loads persisted cron schedules, validates time zones/cron expressions, refreshes them periodically, and ensures only one scheduler process holds the PostgreSQL advisory lock. It invokes the same jobs used by the CLI. |
| `main.py` | CLI boundary. Parses command-line strings into enums, dispatches one-shot work, and serializes typed result records to JSON. |

### NBA client and typed data classes

| Class | Responsibility and how it is used |
|---|---|
| `NbaStatsClient` | Rate-limits and retries NBA Stats requests, then converts endpoint DataFrames into validated DTOs. Network/provider details stop here. |
| `NbaStatsDto` | Shared Pydantic configuration for provider DTOs. Unknown extra provider columns are ignored; fields used by ingestion are explicitly declared. |
| `ScheduleGameDto` | Names and types the schedule columns used for dates, teams, scores, and game status. |
| `PlayerGameLogDto`, `TeamGameLogDto` | Name and type the game-log columns used for player and team box scores. |
| `StandingDto` | Names and types the current conference/division standings columns. |
| `RosterPlayerDto`, `TeamDto` | Validate roster rows and static team catalog rows. |
| `DomainRecord` | Base for normalized Pydantic models; rejects undeclared fields so misspelled domain attributes fail validation. |
| `SeasonRecord`, `TeamRecord`, `TeamSeasonRecord` | Typed inputs for season, franchise/exhibition team, and season-specific conference/division persistence. |
| `PlayerRecord`, `PlayerRosterRecord`, `RosterEntryRecord` | Typed player identity and roster rows; `RosterEntryRecord` groups the player and roster facts that are written together. |
| `GameRecord`, `GameStatFields`, `PlayerGameStatsRecord`, `TeamGameStatsRecord` | Typed schedule and game-box-score persistence records. `GameStatFields` shares stat fields without duplicating conversion logic. |
| `PlayerSeasonStatsRecord`, `TeamStandingRecord` | Typed inputs for derived player averages and the provider’s standings result. |
| `TeamSummary`, `PlayerSummary`, `StandingSummary`, `GameSummary`, `PlayerSeasonStatsSummary` | Typed query projections returned to the CLI/application layer. |
| `JobParameters`, `JobScheduleRecord`, `IngestionRunSummary` | Typed job arguments and schedule/run-history results. |
| `GameType`, `GameStatus`, `SeasonType`, `IngestionJobId`, `JobRunStatus`, `SyncCommand`, `QueryCommand`, `JobAdminCommand` | Enums for domain classifications, job/run identities, and CLI subcommands. Shared values are declared once rather than repeated as string literals. |

### Services and jobs

| Class | Responsibility and how it is used |
|---|---|
| `TeamsService` | Syncs the static team catalog and season rosters; converts client DTOs into `TeamRecord`, `PlayerRecord`, and `PlayerRosterRecord`. |
| `GamesService` | Validates the season, maps schedule DTOs to `GameRecord`, stores schedule-only opponents as non-NBA teams, and skips games whose participants have not yet been assigned. |
| `GameStatsService` | Maps player/team game logs into typed game-stat records, upserts them, then asks the repository to refresh player season averages. |
| `StandingsService` | Maps the provider’s standings into `TeamStandingRecord`; conference and division ranks are provider values, not calculated locally. |
| `PlayerService` | Provides the player and season-average query operations used by `QueryService`. |
| `QueryService` | Presents read operations for teams, players, games, standings, stats, and recent job runs. Its results are typed summary records. |
| `IngestionJob` | Shared execution wrapper: creates a run-history row, executes work, records counts or failure, logs the outcome, and re-raises errors. |
| `SyncTeamsJob`, `SyncRostersJob`, `SyncScheduleJob`, `SyncBoxScoresJob`, `SyncStandingsJob` | Small job adapters that call the corresponding domain service and return a `JobResult`. The scheduler and one-shot CLI both use these same instances. |

### Database classes

`Base` is the SQLAlchemy declarative base. Each model corresponds to one durable
table and is created/changed only through Alembic migrations:

| Model | Stored data |
|---|---|
| `Season` | Canonical season identifier and start/end years. |
| `Team`, `TeamSeason` | Team identity, NBA/non-NBA flag, and season-specific conference/division. |
| `Player`, `PlayerRoster` | Player identity and team membership/roster details for a season. |
| `Game` | Season schedule, game type/status, teams, dates, and final scores. |
| `PlayerGameStats`, `TeamGameStats` | Per-game box-score facts, the source for recalculating player season averages. |
| `PlayerSeasonStats` | Read-friendly regular-season averages and shooting percentages. |
| `TeamStanding` | Latest official standings for a season; historical daily snapshots are not stored. |
| `IngestionRun` | Run status, counts, parameters, and error message for each job execution. |
| `JobSchedule` | Enabled state, cron expression, and time zone for each registered job. |

| Repository | Responsibility |
|---|---|
| `NbaRepository` | Typed data upserts and domain queries. Each bulk operation uses a transaction; larger upserts are batched. Only this layer converts validated records into mappings for SQLAlchemy’s PostgreSQL bulk insert. |
| `IngestionRunRepository` | Creates, completes, fails, and lists `IngestionRun` records. |
| `JobScheduleRepository` | Initializes defaults without overwriting user edits, returns typed schedules, and persists enable/cron changes. |

## Local setup

From the repository root in PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Compose starts PostgreSQL and a single scheduler container. The scheduler applies
Alembic migrations before starting. To backfill the current and previous NBA
seasons once:

```powershell
docker compose run --rm ingestion-scheduler python main.py setup
```

Run one operation once, or query stored data:

```powershell
docker compose run --rm ingestion-scheduler python main.py sync schedule --season 2026-27
docker compose run --rm ingestion-scheduler python main.py query teams
docker compose run --rm ingestion-scheduler python main.py query players --team-id 1610612738 --season 2026-27
docker compose run --rm ingestion-scheduler python main.py query standings --season 2026-27
docker compose run --rm ingestion-scheduler python main.py query player-stats --season 2026-27
docker compose run --rm ingestion-scheduler python main.py query runs
```

The one-shot sync commands use idempotent PostgreSQL upserts. Running one again
updates the same provider-keyed records rather than inserting duplicates.

## Intended long-running operation

Use one persistent `ingestion-scheduler` container for recurring jobs; do not
start multiple schedulers manually. PostgreSQL holds the data and job settings,
and the advisory lock prevents a second scheduler from running jobs concurrently.
On startup the scheduler applies migrations, registers the configured jobs, and
polls `job_schedules` for edits. Jobs resolve the current season when they run.

1. Start the database and scheduler with `docker compose up -d --build`.
2. Run `docker compose run --rm ingestion-scheduler python main.py setup` once
   for the initial current/previous-season load.
3. Leave the scheduler running. Use `docker compose logs -f ingestion-scheduler`
   and `docker compose run --rm ingestion-scheduler python main.py query runs`
   to check operation; use `jobs list`, `jobs set`, `jobs enable`, or `jobs
   disable` to manage schedules without restarting.
4. Stop containers with `docker compose down` when needed. The named database
   volume remains. Do not remove that volume if the stored data must be kept.

The NBA Stats service is unofficial and subject to network restrictions. Some
networks intercept HTTPS using a private root CA that Windows trusts but Docker
does not. Place an approved PEM-encoded root CA certificate (`*.crt`) in the
repository-root `.certs` directory. Compose mounts that directory read-only;
container startup adds its certificates to the system trust store, which
`REQUESTS_CA_BUNDLE` uses. The directory is git-ignored because trusted roots are
machine/network-specific. Do not turn off certificate verification.

For native development, install `requirements.txt` from this directory, then run
`python main.py db upgrade` before using the `setup`, `sync`, `query`, or `jobs`
commands. The repository-root `.env` configures the local database; the Compose
service overrides the database host to `postgres` on the Compose network.
If you add or update a certificate in `.certs`, recreate the scheduler with
`docker compose up -d --build`. TLS verification stays enabled.

For development, install `requirements-dev.txt` instead of `requirements.txt`
to include the static type checker. From this directory run:

```powershell
python -m mypy clients database domain jobs services main.py scheduler_service.py settings.py
```

The checker requires explicit types on application functions. External NBA API
column names remain strings only in `clients/nba_stats_dto.py`; database column
names remain in SQLAlchemy models and repository queries.

## Scheduled jobs

Schedules are stored in the `job_schedules` table. The scheduler checks for
changes every 15 seconds by default, so cron expressions and enabled flags can
be changed without restarting it:

```powershell
docker compose run --rm ingestion-scheduler python main.py jobs list
docker compose run --rm ingestion-scheduler python main.py jobs set sync-box-scores --cron "*/15 1-5 * * *" --timezone America/New_York
docker compose run --rm ingestion-scheduler python main.py jobs disable sync-rosters
docker compose run --rm ingestion-scheduler python main.py jobs enable sync-rosters
```

Default schedules use `America/New_York`:

| Job | Default cron | Data |
|---|---|---|
| `sync-teams` | `0 5 * * 1` | Static team identities, weekly |
| `sync-rosters` | `30 5 * * *` | Current-season roster, daily |
| `sync-schedule` | `0 6 * * *` | Current-season games, daily |
| `sync-box-scores` | `*/30 1-5 * * *` | Reconcile current-season team and player box scores |
| `sync-standings` | `15 7 * * *` | Current-season conference/division standings |

Cron expressions follow the standard five-field format. The scheduler uses a
PostgreSQL advisory lock so only one scheduler process can run at a time. Each
job run is recorded in `ingestion_runs`; failed jobs are logged and marked failed.

## Stored data

- Teams, season-specific conference/division membership, players, and rosters
- Season schedules/results, per-game team stats, and per-game player stats
- Recalculated player season averages and current official standings
- Job schedule configuration and ingestion run history

Schedule-only opponents that are not NBA franchises are retained in `teams`
with `is_nba=false`; team and roster queries default to NBA franchises.

Player season summaries are recalculated from game-level records after box-score
ingestion, so provider corrections flow through to the averages. Standings are
the latest provider result, not a historical daily snapshot.

The NBA Stats endpoints used through `nba_api` are not an officially supported
service contract and may throttle or change. For production fantasy availability
or injury data, choose a provider with an appropriate documented feed and usage
rights.
