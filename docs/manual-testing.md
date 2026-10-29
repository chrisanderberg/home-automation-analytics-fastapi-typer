# Manual acceptance check

Run these steps yourself in the VM. Allow about 15 minutes. Stop at the first
unexpected result and keep the command, response, and expected result for diagnosis.
This checks the running service and the installed CLI, not just the test suite.

## 1. Open the service

In a VM terminal:

```sh
cd /path/to/home-automation-analytics
curl -i http://127.0.0.1:8000/controls
```

Expect HTTP 200 and a JSON list. Open `http://127.0.0.1:8000/docs` in the VM's
browser. This is interactive API documentation, not a dashboard. Expand an
operation, click **Try it out**, fill its inputs, and click **Execute**.

If a later Docker command reports permission denied, open a new login session
to pick up Docker group membership. In this existing agent session,
`sudo -u "$(id -un)" -- docker compose ...` also refreshes the group membership.

## 2. Try definition operations manually

In the API documentation, POST `/controls` with:

```json
{"id":"manual-empty","name":"Manual test","description":"Temporary unused control"}
```

Expect 201. Repeat it and expect 409. GET `/controls/manual-empty` should return
the same definition. PATCH that control with `{"name":"Renamed"}` and expect
200, with the identifier and description preserved. PATCH with
`{"id":"different"}` and expect 422.

Open `http://127.0.0.1:8000/controls/manual-empty/data.csv`. Expect a CSV with only
the seven-column header. DELETE `/controls/manual-empty` and expect 204. GET it
again and expect 404. These steps demonstrate that unused definitions can be
removed. If the identifier already existed before testing, use a different
unused identifier rather than deleting somebody else's definition.

## 3. Load a known dataset for inspecting reports

The following helper populates sample data through the API and saves the export.
It creates `demo-living-room` and `demo-bedroom`. These are sample controls, not
real home-automation observations. Run it once; it stops on a name conflict.
If either sample control already exists, inspect it before proceeding rather
than assuming its data matches this walkthrough.

```sh
uv run python scripts/operator_workflow.py seed
cat workflow-output/evidence.csv
```

Expect one header plus exactly these five rows:

```csv
X,occupied,active-only,100,100,1,4
X,occupied,all-models,100,100,1,4
Y,evening,active-only,100,100,2,3
Y,evening,all-models,100,100,2,3
Z,occupied,active-only,100,100,1,9
```

In the API docs, GET `/controls/demo-living-room/models` and inspect X, Y, and Z.
GET the conditions and variants too. Open
`http://127.0.0.1:8000/controls/demo-bedroom/data.csv`; it should remain header-only.

## 4. Run and inspect the CLI yourself

```sh
uv run haa-report --help
uv run haa-report rank workflow-output/evidence.csv --variant active-only
uv run haa-report rank workflow-output/evidence.csv --variant active-only --format csv
uv run haa-report compare workflow-output/evidence.csv --left active-only --right all-models
uv run haa-report compare workflow-output/evidence.csv --left active-only --right all-models --format csv
```

For ranking, expect Z first at 90%, X second at 80%, Y third at 60%. Observed
acceptability is 50% for all three. This distinction is intentional.

For comparison, X has rank 1 on both sides and Y has rank 2 on both sides.
Their rank and percentage-point changes are zero. Z is excluded as absent on
the right, with no comparison ranks or changes. The terminal explains that
these ranks use the shared population. CSV should contain the same information.

Try an invalid selection:

```sh
uv run haa-report rank workflow-output/evidence.csv --variant does-not-exist
echo $?
```

Expect an unavailable-variant error and a nonzero exit code.

## 5. Test retry safety and protected changes

In the API docs, POST `/controls/demo-living-room/observations` with
Idempotency-Key `sample-0` and this exact body:

```json
{
  "model": "Z",
  "condition": "occupied",
  "variant": "active-only",
  "acceptable_holding_ms": 100,
  "unacceptable_holding_ms": 100,
  "acceptable_to_unacceptable_transitions": 1,
  "unacceptable_to_acceptable_transitions": 9
}
```

Expect 204. Download the export again; the counters must stay unchanged.
Change acceptable_holding_ms to 101 with the same key and expect 409. Change it
to -1 and expect 422. Both failures must leave the export unchanged.

PATCH `/controls/demo-living-room/models/Z` with `{"name":"Renamed Z"}`.
Expect 200 and the updated metadata. The export should still use identifier Z
and the same counters. DELETE this model and then DELETE the control: both must
return 409, and all evidence must remain present.

## 6. Prove offline use and restart persistence

Save baseline report files:

```sh
uv run haa-report rank workflow-output/evidence.csv --variant active-only --format csv > workflow-output/manual-rank-before.csv
uv run haa-report compare workflow-output/evidence.csv --left active-only --right all-models --format csv > workflow-output/manual-compare-before.csv
docker compose stop
curl --max-time 3 http://127.0.0.1:8000/controls
```

Expect the curl request to fail because the service is stopped. Now run:

```sh
uv run haa-report rank workflow-output/evidence.csv --variant active-only --format csv > workflow-output/manual-rank-offline.csv
uv run haa-report compare workflow-output/evidence.csv --left active-only --right all-models --format csv > workflow-output/manual-compare-offline.csv
diff -u workflow-output/manual-rank-before.csv workflow-output/manual-rank-offline.csv
diff -u workflow-output/manual-compare-before.csv workflow-output/manual-compare-offline.csv
docker compose up --wait --wait-timeout 180
curl --fail http://127.0.0.1:8000/controls/demo-living-room/data.csv -o workflow-output/manual-after-restart.csv
diff -u workflow-output/evidence.csv workflow-output/manual-after-restart.csv
```

Every diff should print nothing and return 0. Repeat the original sample-0
submission from step 5 and expect 204 with no counter change. The service should
be healthy again in `docker compose ps`.

## Finish

Record which steps passed and any unexpected responses. Leave the service
running after step 6. Sample controls containing evidence intentionally cannot
be deleted through the API. Keep them labeled as demo data. Do not remove the
PostgreSQL volume to clean them up if it contains anything you want to retain.

Manual acceptance is complete when each expected result above has been observed.
Then choose the first real control and plan its measurement integration.
