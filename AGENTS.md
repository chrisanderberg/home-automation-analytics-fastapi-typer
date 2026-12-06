## Agent skills

### Issue tracker

Specs and tickets live in local Markdown under `.scratch/`. Before creating, reading, or updating them, read `docs/agents/issue-tracker.md`.

### Triage labels

Use the default five triage labels. Before triaging work, read `docs/agents/triage-labels.md`.

### Domain docs

This repository has one domain context. Before exploring or changing domain behavior, read `docs/agents/domain.md`.

### Targeted tests

Run these from the repository root. Pass a pytest node ID to narrow any command
to a single test. See [README.md](README.md#verification) for prerequisites.

| Change | Start here | Focused command |
| --- | --- | --- |
| Offline reports | `src/analytics/reporting.py` and the shared `src/analytics/calculations.py` | `uv run pytest tests/test_reporting.py tests/test_comparison.py` |
| Database behavior | `src/analytics/app.py` for the application factory, and `migrations/versions/` for schema changes | `uv run pytest tests/test_definitions.py tests/test_evidence.py tests/test_ownership.py` |
| Browser behavior | `src/analytics/web_reporting.py`, `src/analytics/web_configuration.py`, and `src/analytics/templates/` | `uv run pytest tests/test_web_report.py tests/test_web_configuration.py` |

### Browser failure evidence

When a synthetic Playwright test fails, open the directory printed under
`Browser failure evidence` in the pytest failure output. Look in
`browser-failures/` at the repository root if you missed the output.

- Open `screenshot.png` to see the page at failure.
- Run `uv run playwright show-trace browser-failures/<test-directory>/trace.zip`
  to replay the browser actions and inspect page snapshots.
- Read `diagnostics.json` for the pytest test ID, page URL, viewport, uncaught
  page errors, failed requests, and HTTP responses with status 400 or higher.

Use the shared `browser_page` fixture for new synthetic Playwright tests.
Passing tests discard their recordings. The ignored failure directories can
be deleted after inspection.

### Reviews

Before reviewing changes or preparing a PR for review, read `docs/agents/review.md`. Follow its mandatory review completion gate after local review, including CodeRabbit reruns until clean.

### Implementation handoff

Before finishing an implementation task, complete the implementation handoff in `docs/agents/issue-tracker.md`. Require the review completion check in `docs/agents/review.md` before final handoff.

### Portability and privacy

Use repository-relative paths and generic examples in tracked files. Keep personal names, usernames, email addresses, machine-specific home paths, and real credentials out of documentation, fixtures, and commit messages. Keep deployment credentials in ignored local configuration.

## Inspect a seeded development app

From the repository root on a POSIX host, run:

```sh
uv run --locked python scripts/dev_app.py start
```

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Docker](https://docs.docker.com/get-started/get-docker/) first. Start Docker
and check that `docker info` succeeds. If the PostgreSQL image is missing and
the pull fails, restore registry access and retry `docker pull postgres:17`.
If Python is missing, run `uv python install 3.12`. Chromium and deployment
configuration are unnecessary for startup.

The command verifies the overview scenario before printing report, configuration,
Swagger, and CSV export links. Use `start --scenario NAME` for another scenario
listed by `uv run --locked haa-demo list` as supporting service seed and verify.
Edit the checkout and refresh the same report URL. Run the printed `status ID`
and `stop ID` commands from this checkout. Each instance uses separate loopback
ports and its own PostgreSQL container. The CSVs and logs stay under
`workflow-output/dev-app/ID/` after stop. On failure, open the log named by the
command.

- App factory and API routes: [app.py](src/analytics/app.py).
- Shared report calculations: [calculations.py](src/analytics/calculations.py).
- Report routes and templates: [web_reporting.py](src/analytics/web_reporting.py)
  and [templates](src/analytics/templates/).
- Seed and browser checks: [test_demo_service.py](tests/test_demo_service.py)
  and [test_web_report.py](tests/test_web_report.py).

For packaged deployment verification, run
`uv run --locked python scripts/verify_compose.py`. See
[operations](docs/operations.md) for its prerequisites.
