# Ingestion Service CLI Implementation Plan

## Status

Complete on the `feat/ingestion-service-cli` branch. All batches (0–8) are implemented based on [architecture-plan.md](architecture-plan.md). Test work was intentionally excluded per the user direction.

## Scope and constraints

- Keep `argparse` and preserve command behavior unless a naming/help improvement is clearly useful.
- Use built-in command modules and explicit static routing. Do not add a plugin registry.
- Keep JSON output for query and job-list commands.
- Add concise command errors and conventional nonzero exit statuses.
- Do not add or run tests in this effort. Keep the plan's review tasks to source/diff inspection and any agreed non-test checks.
- Keep the existing one-shot CLI + long-running scheduler model. Do not add an API or task queue.

## Current code map

| Current responsibility | Current location | Planned destination |
|---|---|---|
| Parser and argument definitions | `ingestion/ingestion-service/main.py:build_parser` | `cli/parser.py` |
| Alembic upgrade command | `main.py:_upgrade_database` | `cli/commands/db.py` (called before constructing `NbaService`) |
| JSON serialization | `main.py:_print_rows` | `cli/output.py` |
| Sync dispatch | `main.py:_run_sync` and `main()` | `cli/commands/sync.py` |
| Setup flow | `main()` | `cli/commands/setup.py` |
| Query selection | `main()` | `cli/commands/query.py` |
| Schedule administration | `main()` with `SchedulerService` | `cli/commands/jobs.py` |
| Scheduler process startup | `main()` | `cli/commands/scheduler.py` |
| Process setup/cleanup and top-level failures | `main()` | Remain in `main.py` |
| Schedule, lock, and APScheduler lifecycle | `scheduler_service.py` | Remain in `SchedulerService`; stop closing `NbaService` there |

The existing application services/jobs already implement ingestion behavior. The command modules should only translate CLI arguments to those existing calls and decide how to present results.

## Target structure

```text
ingestion/ingestion-service/
  main.py
  scheduler_main.py             # long-running worker process bootstrap
  cli/
    __init__.py
    parser.py
    application.py
    output.py
    commands/
      __init__.py
      db.py
      setup.py
      sync.py
      query.py
      jobs.py
      scheduler.py
```

Keep `main.py` at the service root for the operator CLI. `scheduler_main.py` is the dedicated bootstrap for the deployed long-running worker. `db` is a special command that runs Alembic without constructing `NbaService`; the application dispatcher handles all other CLI command groups with one shared service instance.

## Batch 0: Record selected architecture decisions

**Status:** Complete  
**Unblocks:** Batches 1–8

- [x] Keep `argparse`, use built-in command modules, keep JSON output, and use static routing.
- [x] Preserve command behavior by default; improve names/help only when the improvement is clear.
- [x] Add concise CLI errors with conventional nonzero exit statuses.
- [x] Do no added test work.
- [x] Use `python scheduler_main.py` for the deployed worker and retain `python main.py scheduler start` as a compatibility/manual route to the same scheduler implementation.
- [x] Have each process entry point (`main.py` and `scheduler_main.py`) close the `NbaService` it creates; `SchedulerService` owns APScheduler shutdown and advisory-lock cleanup only.

These decisions are reflected in the architecture plan and in the tasks below. No architecture decision currently blocks implementation.

## Batch 1: Create CLI package and move parser definitions

**Status:** Complete  
**Outcome:** The same command tree is built by `cli/parser.py`; `main.py` no longer defines argument groups.

### Tasks

1. Create `ingestion/ingestion-service/cli/__init__.py` and `cli/commands/__init__.py`.
2. Move `build_parser()` from `main.py` into `cli/parser.py`, retaining its return type and current subparser structure.
3. Preserve the existing command groups and options:
   - `db upgrade`
   - `setup --seasons ...`
   - `sync teams|rosters|schedule|box-scores|standings|season --season ...` as currently defined by `SyncCommand`
   - `query teams|players|standings|games|player-stats|runs`
   - `scheduler start`
   - `jobs list|set|enable|disable`
4. Preserve current enum-backed choices (`SyncCommand`, `QueryCommand`, `IngestionJobId`, `JobAdminCommand`) and default season/timezone behavior.
5. Keep imports at the CLI boundary. The parser may use `SeasonCalendar` and `Settings` to set defaults, but should not instantiate `NbaService`, access repositories, or call providers.
6. Update `main.py` to import and call `build_parser()` from `cli.parser`.
7. Inspect help text and parser definitions against the previous implementation. Do not add parser tests under the current no-test-work decision.

### Review checks

- All prior top-level and nested command names/options are present.
- Invalid/missing required arguments continue to be rejected by `argparse` with a nonzero exit.
- No service or database connection is created just by building the parser.

## Batch 2: Extract output serialization

**Status:** Complete  
**Outcome:** JSON rendering for typed query/admin records has one CLI helper.

### Tasks

1. Create `cli/output.py`.
2. Move `_print_rows()` there as a typed helper accepting `Sequence[DomainRecord]`.
3. Keep `model_dump(mode="json")`, list serialization, two-space indentation, and stdout destination.
4. Import and use `print_rows()` from query and job-list handlers in later batches.
5. Do not add a human-readable output mode or a format flag in this refactor.

### Review checks

- Pydantic values still serialize in JSON mode (including dates/enums/UUIDs).
- Output remains JSON on stdout; diagnostics go to stderr/logging.

## Batch 3: Extract setup and sync commands

**Status:** Complete  
**Outcome:** Setup/sync CLI translation is in focused modules; ingestion logic remains in `NbaService` and jobs.

### `cli/commands/setup.py`

1. Add `run(args: argparse.Namespace, service: NbaService) -> None`.
2. Move the current `setup` branch from `main()`.
3. Use `args.seasons` when provided; otherwise use `SeasonCalendar.recent_seasons(2)`.
4. Validate each season with `season_years()` before calling `service.setup(seasons)`.
5. Do not move season validation or ingestion behavior into the parser.

### `cli/commands/sync.py`

1. Add `run(args: argparse.Namespace, service: NbaService) -> None`.
2. Move `_run_sync()` and the current sync branch from `main()` into this module.
3. Parse `args.sync_command` as `SyncCommand`.
4. For `SyncCommand.SEASON`, call `service.sync_season()` with the provided/default season.
5. For the individual commands, resolve `SyncCommand.job_id`, construct `JobParameters` exactly as today, and call the existing registered job's `execute()`.
6. Keep the current defensive error for a sync enum without a registered job.
7. Do not duplicate run-history, service, or provider logic; existing jobs already own run tracking.

### Review checks

- `setup` still runs teams once and then roster, schedule, box scores, standings for each requested season, using `NbaService.setup()`.
- Individual sync commands and `sync season` still use the existing job/service paths.
- No command handler constructs another `NbaService`.

## Batch 4: Extract query and job administration

**Status:** Complete  
**Outcome:** Read-only data queries and schedule administration are split into their own command modules.

### `cli/commands/query.py`

1. Add `run(args: argparse.Namespace, service: NbaService) -> None`.
2. Move the current `QueryCommand` branch and result selection from `main()`.
3. Preserve all current dispatches:
   - teams -> `service.queries.teams()`
   - players -> `service.queries.players.list_players(args.team_id, args.season)`
   - standings -> `service.queries.standings(args.season)`
   - games -> `service.queries.games(args.season)`
   - player-stats -> `service.queries.players.list_season_stats(args.season)`
   - runs -> `service.queries.recent_runs()`
4. Send all results through `cli.output.print_rows()`.
5. Keep these read-only operations on PostgreSQL through `QueryService`/repositories; do not call `NbaStatsClient` from the CLI.

### `cli/commands/jobs.py`

1. Add `run(args: argparse.Namespace, service: NbaService) -> None`.
2. Move current `jobs` dispatch from `main()`.
3. Construct `SchedulerService(service)` once for the command.
4. Preserve `list`, `set`, `enable`, and `disable` behavior and enum conversion.
5. For `list`, use `cli.output.print_rows()`; for mutations, preserve the current no-result output unless a clear CLI message is agreed.
6. Keep cron/timezone validation and repository persistence in `SchedulerService` and `JobScheduleRepository`.

### Review checks

- Query commands only read PostgreSQL; they do not make provider requests.
- Job mutations retain current validation and persist changes so the running scheduler sees them during its polling refresh.
- Query and list JSON output remains unchanged.

## Batch 5: Extract database and scheduler commands; add static dispatcher

**Status:** Complete  
**Outcome:** `CliApplication` routes command groups while database upgrade stays independent of `NbaService`.

### `cli/commands/db.py`

1. Move `_upgrade_database()` into a database command module.
2. Build the Alembic config path relative to the service directory, not the process's current working directory. For this module path (`cli/commands/db.py`), resolve the service root from the module path and select `alembic.ini` there.
3. Keep `command.upgrade(config, "head")` behavior.
4. Ensure the `db` command can run before constructing `NbaService`.

### `cli/commands/scheduler.py`

1. Add `run(args: argparse.Namespace, service: NbaService) -> None`.
2. Validate/use the existing `scheduler start` arguments and call `SchedulerService(service).run_forever()`.
3. Keep scheduler startup behavior in `SchedulerService`; this handler should only invoke it. The Docker process entry point is handled below.

### `cli/application.py`

1. Add `CliApplication` with one `NbaService` dependency.
2. Route `setup`, `sync`, `query`, `jobs`, and `scheduler` to their command module's `run()` function.
3. Use an explicit static mapping or clear `if`/`elif` dispatch. Do not add dynamic imports, plugin registration, or a second application/service container.
4. Handle `db` outside the application dispatcher because it does not require `NbaService`.
5. Raise a clear internal error for an unhandled top-level command rather than silently doing nothing.

### Review checks

- The dispatcher contains routing only, not command-specific business rules.
- One `NbaService` instance is shared through the whole command invocation.
- Existing command modules do not import one another just to dispatch.

### Dedicated scheduler process entry point

1. Add `scheduler_main.py` at the service root as a small process bootstrap.
2. Configure the same logging format used by the CLI.
3. Construct one `NbaService`, call `SchedulerService(service).run_forever()`, and close the service in `finally`.
4. Keep `main.py scheduler start` routed through `cli/commands/scheduler.py` so existing invocations still work; both paths must use the same `SchedulerService` and must not duplicate scheduling logic.
5. Change the Dockerfile's final command from `python main.py scheduler start` to `python scheduler_main.py`, retaining certificate update and Alembic migration startup steps.
6. Keep one scheduler container and the existing PostgreSQL advisory lock. This makes the worker process explicit; it does not make CLI commands communicate with the running scheduler.

## Batch 6: Establish process-level service cleanup

**Status:** Complete  
**Outcome:** Each process entry point owns cleanup of the `NbaService` it created, including the blocking scheduler process.

### Tasks

1. Keep parser construction and logging setup in `main.py`; parse args before creating application services.
2. For `db upgrade`, call the database handler and return without constructing `NbaService`.
3. For one-shot commands, construct exactly one `NbaService` and `CliApplication` in `main.py`.
4. Put `application.run(args)` in a `try/finally` that always calls `service.close()`.
5. In `SchedulerService.run_forever()`, retain its existing `finally` responsibilities for scheduler shutdown, advisory unlock, and lock-connection close.
6. Remove `self._nba_service.close()` from `SchedulerService.run_forever()` after confirming the process entry point owns cleanup.
7. Ensure both `main.py scheduler start` and `scheduler_main.py` close their own service after scheduler shutdown or startup failure.
8. Ensure startup failure before service construction does not attempt to close an uninitialized service.
8. Keep the existing single scheduler process and advisory-lock behavior unchanged.

### Review checks

- One-shot command exceptions still close the database engine.
- Scheduler normal shutdown, lock contention, and startup exceptions still release/close the lock connection; the active process entry point then closes `NbaService`.
- No path closes `NbaService` twice.

## Batch 7: Add concise CLI error reporting and exit statuses

**Status:** Complete  
**Outcome:** Expected failures are readable; failures remain failures and produce nonzero exit statuses.

### Tasks

1. Change the process entry point to return an integer status and exit through `raise SystemExit(main())` (or equivalent).
2. Keep `argparse`'s built-in usage errors and exit statuses.
3. At the CLI boundary, distinguish expected user/configuration errors from unexpected failures. Expected errors should print a concise message to stderr and return a documented nonzero status.
4. For unexpected exceptions, preserve diagnostic detail in logs (including traceback) and print a concise stderr message; do not expose a traceback as the normal operator-facing output.
5. Do not swallow job failures. `IngestionJob.execute()` must still mark the run failed and re-raise; the CLI must return nonzero.
6. Avoid duplicate tracebacks for exceptions already logged by a job where practical, while retaining enough context for the CLI failure.
7. Do not alter error handling inside domain services/repositories as part of this batch.

### Review checks

- A successful command exits with status 0.
- Invalid CLI syntax retains `argparse` behavior.
- Expected schedule/argument validation failures produce concise stderr and nonzero status.
- Provider/database/job failures remain logged, preserve ingestion run failure records where applicable, and exit nonzero.

## Batch 8: Update documentation and close the refactor

**Status:** Complete  
**Outcome:** Source layout, architecture plan, and operator docs agree.

### Tasks

1. Update `ingestion/ingestion-service/README.md` only where command invocation, errors, lifecycle, or runtime descriptions changed.
2. Set Docker's command to `python scheduler_main.py`; preserve `python main.py scheduler start` as a supported manual/compatibility command.
3. Update the structure/data-flow section to show `main.py -> cli parser/application/commands -> NbaService` and retain the existing services/jobs/repositories flow.
4. Mark the architecture plan's final choices and remove stale alternatives that no longer need to be discussed.
5. Update batch statuses in this plan as work is completed; link the implementing PR/commit if useful.
6. Review the complete source diff and documentation for accidental command behavior changes.
7. Do not add or run tests in this effort, per the current user direction. State that test work was intentionally excluded in the final work report.

## Suggested implementation/review order

1. Batch 0 records the selected direction and is complete.
2. Batch 1 parser extraction.
3. Batch 2 output helper.
4. Batches 3 and 4 command modules; these can be separate review units.
5. Batch 5 static dispatcher and database/scheduler routing.
6. Batch 6 lifecycle ownership; review this separately because it changes cleanup behavior.
7. Batch 7 error reporting and exit status; review separately because it changes operator-visible failures.
8. Batch 8 documentation and final diff review.

No batch requires adding a test framework or test files. Do not combine the lifecycle and error-reporting changes with simple file moves if splitting them makes the diff easier to review.
