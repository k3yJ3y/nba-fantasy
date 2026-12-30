# Ingestion Service Command Architecture Plan

## Status

Implemented. The refactor described below is complete on the `feat/ingestion-service-cli` branch.

## Purpose

Make it straightforward to add and maintain commands for the NBA ingestion service while keeping the runtime model clear:

- one-shot operations run to completion and exit;
- the scheduler is a long-running process that reads schedules from PostgreSQL and runs ingestion jobs;
- both paths reuse the existing application services, jobs, and repositories.

This plan focuses on organizing the existing command interface. It does not propose an HTTP API, task queue, frontend, or new fantasy features.

## Current state

Before this refactor, `ingestion/ingestion-service/main.py` owned argument parsing, command dispatch, JSON output, Alembic upgrade invocation, and `NbaService` lifecycle handling. It supported database migration, setup, sync, query, scheduler start, and scheduled-job administration.

The Docker Compose scheduler container runs a long-lived scheduler process. One-shot CLI invocations are separate processes/containers that use PostgreSQL directly. The scheduler advisory lock prevents a second scheduler from running concurrently; it is not a command channel between CLI processes and the scheduler.

Existing business behavior already lives outside `main.py` in services, jobs, repositories, and `SchedulerService`. The proposed change is chiefly about command organization and clear ownership.

## Goals

1. Make the entry point small and easy to understand.
2. Give each command group a clear place for its parser options and behavior.
3. Make shared dependencies and process cleanup explicit.
4. Preserve current command names, arguments, output, and runtime behavior unless a separate decision approves a change.
5. Keep it simple to add command groups without introducing a plugin framework or server architecture prematurely.

## Out of scope

- Changing ingestion behavior, database schemas, or job schedules.
- Replacing `argparse` with another CLI framework.
- Sending commands to the scheduler process over HTTP or a message queue.
- Adding a web API, UI, or distributed worker system.

## Recommended structure

```text
ingestion/ingestion-service/
  main.py                         # one-shot operator CLI entry point
  scheduler_main.py               # deployed long-running scheduler entry point
  cli/
    __init__.py
    parser.py                     # argparse command tree and flags
    application.py                # thin command-group dispatcher
    output.py                     # typed record -> JSON output helpers
    commands/
      __init__.py
      db.py
      setup.py
      sync.py
      query.py
      jobs.py
      scheduler.py
```

The `cli` name means command-line interface. It names the operator-facing boundary, not the runtime type: the `scheduler` command still starts a long-running process.

### Responsibility boundaries

| Component | Owns | Does not own |
|---|---|---|
| `main.py` | Parse operator args, handle one-shot process startup/shutdown, call the CLI application | Detailed behavior for every command |
| `scheduler_main.py` | Start the deployed scheduler process and close the service it creates | Scheduler logic and schedule persistence |
| `cli/parser.py` | Command names, options, defaults, help text | Database operations or business logic |
| `cli/application.py` | Route a parsed command group to its handler | Detailed sync/query/job behavior |
| `cli/commands/*.py` | Translate arguments to service/job calls and choose user-facing output | SQL, provider requests, or domain rules |
| Existing services/jobs/repositories | Ingestion and domain behavior, persistence, run history | CLI syntax or terminal formatting |
| `SchedulerService` | Long-running scheduling, refreshing schedules, running jobs, scheduler shutdown and lock handling | Process-level `NbaService` ownership or one-shot CLI parsing |

### Example execution flow

```text
python main.py query teams
  -> main.py parses arguments
  -> construct NbaService
  -> CliApplication dispatches query command
  -> query handler calls QueryService
  -> output helper prints JSON
  -> main.py closes NbaService
```

```text
python main.py scheduler start
  -> main.py parses arguments
  -> construct NbaService
  -> scheduler command calls SchedulerService.run_forever()
  -> SchedulerService shuts down APScheduler and releases its advisory lock
  -> main.py closes NbaService
```

Each process entry point (`main.py` and `scheduler_main.py`) now owns `NbaService.close()`, while `SchedulerService` owns APScheduler shutdown, advisory-lock release, and lock-connection cleanup. This gives each process one lifecycle owner and avoids a service closing an object it did not create.

### Illustrative dispatcher

```python
class CliApplication:
    def __init__(self, service: NbaService):
        self._service = service

    def run(self, args: argparse.Namespace) -> None:
        handlers = {
            "setup": setup.run,
            "sync": sync.run,
            "query": query.run,
            "jobs": jobs.run,
            "scheduler": scheduler.run,
        }
        handlers[args.command](args, self._service)
```

This is illustrative; a direct `if`/`elif` dispatcher is also fine. Choose the simplest form that remains clear. The dispatcher should not become another large command implementation.

### Illustrative command handler

```python
def run(args: argparse.Namespace, service: NbaService) -> None:
    command = SyncCommand(args.sync_command)
    if command is SyncCommand.SEASON:
        service.sync_season(args.season)
        return

    job_id = command.job_id
    if job_id is None:
        raise ValueError(f"No job is registered for {command.value}")

    parameters = (
        JobParameters(season_id=args.season)
        if args.season is not None
        else JobParameters()
    )
    service.jobs[job_id].execute(parameters)
```

Handlers should accept parsed arguments and dependencies rather than constructing their own `NbaService`. This keeps one service instance and a predictable lifecycle per process.

## Runtime model recommendation

Keep the present process model for now:

- PostgreSQL is the shared durable store.
- The scheduler container runs continuously and executes persisted schedules.
- Manual sync, query, setup, and job-admin commands run as separate one-shot processes.
- The scheduler is not an in-memory application server that receives CLI requests.

If future requirements call for immediate commands against a running worker, return values from queued work, or interactive job status, discuss a control API or task queue as a separate architecture decision.

## Decisions and recommendations

The user has provided these constraints for the refactor:

| Topic | Decision / recommendation | Status |
|---|---|---|
| Command clarity and compatibility | Improve names/help when the improvement is clear. Otherwise preserve existing command syntax and behavior for now. | User direction |
| Command organization | Use parser + built-in command modules + a thin dispatcher. | Recommended; consistent with the stated goal of adding built-in commands |
| CLI framework | Keep `argparse`; modularity does not require replacing it. | Recommended |
| Query output | Query commands read the service's PostgreSQL database through `QueryService` and repositories. They do not call NBA Stats. Keep JSON output for now; it is useful for inspection, scripts, and automation. A human-readable mode can be added if operating experience shows a need. | Explained; JSON is current default |
| Error handling | Use concise CLI errors and conventional nonzero exit codes; keep detailed tracebacks in logs or an explicit debug mode. | User approved |
| Verification | No added test work for now. | User direction |
| Command registration | Future commands mean built-in commands maintained in this repository; use explicit/static routing, not a plugin registry. | User direction |
| Scheduler entry point | Use a dedicated scheduler process entry point for the deployed worker; retain `main.py scheduler start` as a compatible/manual route that invokes the same scheduler code. | Selected implementation direction |
| Service lifecycle | Each process entry point owns `NbaService` creation and cleanup. `SchedulerService` owns scheduler start/shutdown and advisory-lock cleanup, but does not dispose the shared database service. | Selected implementation direction |

### Query commands and PostgreSQL

`query teams`, `query players`, `query games`, `query standings`, `query player-stats`, and `query runs` are read-only inspection commands against PostgreSQL via the existing query/repository layer. They help confirm what ingestion has stored and inspect recent job outcomes without opening a database console. `jobs list` also reads schedule rows from PostgreSQL. These commands do not fetch fresh NBA data; sync commands do that.

### Scheduler entry-point options

| Option | Shape | Advantages | Trade-offs | Fit here |
|---|---|---|---|---|
| One command entry point | `python main.py scheduler start` | One documented entry point; easy to use the same image for scheduler and manual commands. | Makes Docker's worker role less explicit and puts one-shot CLI and long-running process startup behind the same entry point. | Fine for a small tool or local use. |
| Dedicated scheduler entry point | `python scheduler_main.py`; keep `python main.py scheduler start` as a compatibility/manual route to the same scheduler service. | Makes the deployed container's long-running role explicit; gives the scheduler process a clear lifecycle owner; preserves the current CLI invocation while avoiding duplicate scheduler implementation. | Adds a small bootstrap file and requires Docker/README updates. It does not create a command channel to the running process. | Recommended long-term because Compose deploys the scheduler as a distinct, continuously running process. |
| API/control process | CLI/API sends a request to a persistent process, often backed by a queue | Supports remote triggering, status endpoints, and interactive operation. | Adds network API, authentication, queueing/reliability, and operational complexity. | Not justified by current requirements. |

Long-term practice is to give each independently deployed process a clear process entry point while sharing application/service code. Here, Docker already runs a persistent scheduler container while setup, sync, query, and job administration are one-shot operations. The recommended long-term shape is therefore a dedicated `scheduler_main.py` for the container and the existing `main.py` for operator commands. Keep the `scheduler start` CLI route during this change for compatibility/manual use, but route both entry points through the same `SchedulerService`. Do not build an API just to avoid launching one-shot commands.

The lifecycle recommendation is to have each process-level entry point create and close its own `NbaService` in `try/finally`. `scheduler_main.py` and `main.py` each own the service instance they construct. `SchedulerService.run_forever()` should shut down APScheduler, release its advisory lock, and close its lock connection, but should not dispose the `NbaService` it was passed. This keeps resource ownership at the composition root and avoids the current special case where `SchedulerService.run_forever()` closes an object it did not create.

### Selected implementation decisions

The implementation plan uses `scheduler_main.py` as Docker's long-running worker entry point and retains `main.py scheduler start` for manual use and compatibility. Both routes invoke the same `SchedulerService`. Each process entry point closes its own `NbaService`; `SchedulerService` shuts down APScheduler, releases the advisory lock, and closes its lock connection.

## Implementation sequence after decisions

1. Confirm the two remaining items above and record them.
2. Extract parser construction to `cli/parser.py` without changing command behavior.
3. Add `cli/output.py` and move the existing typed JSON serialization helper.
4. Move command-group logic into `cli/commands/` modules, preserving service/job calls.
5. Add the thin `CliApplication` dispatcher and keep `main.py` as the operator CLI bootstrap.
6. Add `scheduler_main.py` for the deployed worker while keeping `main.py scheduler start` as a compatibility/manual route.
7. Apply process-entry-point service cleanup ownership and remove `NbaService.close()` from `SchedulerService`.
8. Update the Docker command and service README to use and describe the dedicated scheduler entry point.
9. Apply concise CLI error reporting and review the final diff for command compatibility.

## Documentation placement options

| Location | Best for | Trade-off |
|---|---|---|
| `docs/ingestion-service-cli/architecture-plan.md` | A feature-folder plan covering CLI structure and runtime/deployment decisions, with its implementation plan beside it. | Adds a top-level feature folder under `docs/`. |
| `docs/architecture/ingestion-service-cli/architecture-plan.md` | A feature plan grouped under a shared architecture-documents folder. | Adds an extra directory level and separates feature plans from other feature documentation. |
| `ingestion/ingestion-service/README.md` | Operational instructions users need beside the service. | The detailed decision process can make the README harder to scan and mixes current usage with proposed design. |
| `ingestion/ingestion-service/docs/architecture.md` | Architecture notes specific to this service. | Good if the repository grows multiple services with separate documentation; slightly less discoverable from the repo root. |
| `docs/adr/NNNN-*.md` | A final, accepted decision and its rationale. | ADRs should record decisions, not serve as an unresolved plan with many open questions. |

Recommended home for this discussion draft: `docs/ingestion-service-cli/architecture-plan.md`, with `docs/ingestion-service-cli/implementation-plan.md` alongside it. Once the decisions are accepted, update the architecture plan to reflect the agreed design. If the team uses ADRs, record the durable decisions there and link them from these plans and the service README.

## Implementation status

All batches in [implementation-plan.md](implementation-plan.md) are complete:
- `cli/parser.py`, `cli/output.py`, `cli/application.py`, and `cli/commands/{db,setup,sync,query,jobs,scheduler}.py` are in place.
- `scheduler_main.py` is the deployed worker entry point (`Dockerfile` updated), and `main.py scheduler start` remains supported as a manual/compatibility route.
- Process entry points (`main.py`, `scheduler_main.py`) own `NbaService.close()`; `SchedulerService.run_forever()` only manages APScheduler and its advisory lock connection.
- Concise CLI error reporting and conventional nonzero exit statuses (`0`, `1`, `2`, `130`) are implemented in `main.py` and `scheduler_main.py`.
- Documentation (`README.md`, this plan, and `implementation-plan.md`) is updated to match the code. Test work was intentionally excluded per user direction.
