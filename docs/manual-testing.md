# Manual acceptance check

Run these steps yourself in the VM. Allow about 15 minutes. Stop at the first
unexpected result and keep the command, response, and expected result for diagnosis.
This checks the running service and the installed CLI, not just the test suite.

## 1. Open the service

In a terminal, from your checkout:

```sh
cd /path/to/home-automation-analytics
curl -i http://127.0.0.1:8000/controls
```

Expect HTTP 200 and a JSON list. Open `http://127.0.0.1:8000/docs` in the VM's
browser. This is interactive API documentation, not a dashboard. Expand an
operation, click **Try it out**, fill its inputs, and click **Execute**.

If a later Docker command reports permission denied, open a new login session
to pick up Docker group membership. Then retry the command.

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
uv run haa-report view workflow-output/evidence.csv active-only
uv run haa-report view workflow-output/evidence.csv active-only --details
uv run haa-report compare workflow-output/evidence.csv active-only all-models
uv run haa-report compare workflow-output/evidence.csv active-only all-models --details
```

The grid shows Z ranked 1, X ranked 2, Y ranked 3. With --details, expect
score and evidence tables after the grid, with 90.000000%, 80.000000%, and
60.000000% stationary acceptability respectively. Observed
acceptability is 50% for all three. This distinction is intentional.

For comparison, X has rank 1 on both sides and Y has rank 2 on both sides.
Their rank and percentage-point changes are zero. Z is excluded as absent on
the right, with no comparison ranks or changes. The terminal explains that
these ranks use the shared population. The details option should show the supporting scores and evidence.

Try an invalid selection:

```sh
uv run haa-report view workflow-output/evidence.csv does-not-exist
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
uv run haa-report view workflow-output/evidence.csv active-only --details > workflow-output/manual-view-before.txt
uv run haa-report compare workflow-output/evidence.csv active-only all-models --details > workflow-output/manual-compare-before.txt
docker compose stop
curl --max-time 3 http://127.0.0.1:8000/controls
```

Expect the curl request to fail because the service is stopped. Now run:

```sh
uv run haa-report view workflow-output/evidence.csv active-only --details > workflow-output/manual-view-offline.txt
uv run haa-report compare workflow-output/evidence.csv active-only all-models --details > workflow-output/manual-compare-offline.txt
diff -u workflow-output/manual-view-before.txt workflow-output/manual-view-offline.txt
diff -u workflow-output/manual-compare-before.txt workflow-output/manual-compare-offline.txt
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

### Inspect single-variant detail tables

Run the view command above with COLUMNS=120 and COLUMNS=40. Confirm each score
stays associated with its model and condition as metric groups split into
successive tables. Check both holding durations in milliseconds and both
directional user-initiated transition counts. Long identifiers and headings
must wrap completely, and integer counters must remain intact. N/A denotes
unavailable values; actual zero values remain numeric. Warnings and all
unrankability reasons belong below the tables with model, condition, and variant.
Repeat with FORCE_COLOR=1 and redirect stdout; the saved text must contain no
color escapes. Compare repeated saved reports with the offline checks above.

Inspect comparison details at ordinary and narrow widths:

```sh
COLUMNS=100 uv run haa-report compare workflow-output/evidence.csv active-only all-models --details
COLUMNS=48 uv run haa-report compare workflow-output/evidence.csv active-only all-models --details
```

Check each metric's adjacent variant columns: X/occupied has 80.000000 on
both stationary sides and +0.000000 change; Y/evening has 60.000000 and
+0.000000 change. Evidence durations are 100 ms on each available side.
Z/occupied retains its left-side evidence; right-side values and comparison
ranks/change use N/A. Diagnostics below the tables identify the absent variant.
At narrow widths, identifiers and headers fold while numeric values stay intact.
Each metric group repeats Model and Condition.

### Tied-group rank colors

Use a color-capable terminal with truecolor support. Check view and compare,
each with and without --details, at ordinary width and at 40 columns. Check
every repeated rank in split tables for the same color. Keep long Unicode
identifiers in the fixture to inspect wrapping. Missing and unrankable cells
must stay neutral; one-direction ranks keep their color and warning.

For four combinations, use acceptable holding durations 4,3,2,1, with all
other counters 1, to obtain ranks 1,2,3,4 and midpoint positions
12.5%,37.5%,62.5%,87.5%. Repeat with durations 4,4,1,1 for 25%,75%;
4,4,4,1 for 37.5%,87.5%; and 4,1,1,1 for 12.5%,62.5%.
Equal durations and a singleton must be yellow. An empty CSV with headers
must explain the empty population. In compare, use different tie patterns
on each side and add a combination present only on one side. Excluded
combinations must not affect colors. Equal rank numbers across variants
can have different colors because their tie groups differ.

Redirect both commands with FORCE_COLOR=1 and confirm no ANSI escapes.
Yellow means population midpoint, not a stationary score of 50%.

### Matching report tables and spacing

Run both `view` and `compare`, with and without `--details`, at `COLUMNS=100`
and `COLUMNS=48`. Check complete outer borders, bold terminal headers, column
separators, and a horizontal divider between each pair of data rows. Each table
ends with one blank line; its next heading stays with the next table. Legends,
diagnostics, and population sections have distinct blank-line boundaries.
Repeat with long Unicode model, condition, and variant labels and maximum
64-bit counters. Comparison metric pairs stay together, including Change (pp)
with stationary acceptability. At extremely narrow widths, horizontal overflow
is preferable to lost identifiers or digits. Save output with `FORCE_COLOR=1`
and `CLICOLOR_FORCE=1` and check that no escape codes appear. Retain the saved
export and offline-repeatability checks above.

## Single-variant browser report

Open `/reports` on the running service. Select a control using the keyboard,
submit, select a variant, and submit again. Bookmark and reload the URL. Submit
new evidence through the observations API and refresh to see updated ranks.
Unknown control or variant identifiers should show an error; a registered empty
variant should say No evidence. A variant belonging only to another control must
not resolve.

Check a grid containing ties, a missing combination, zero holding durations,
zero transitions, and one-direction-only evidence. Expect competition ranks,
`—`, `?`, and `⚠` respectively. All reasons must include model, condition, and
variant identities. Colors describe relative position, not absolute quality.
At desktop and narrow widths, verify full identifiers, table borders, visible
legends and diagnostics. Tab to the table region and use arrow keys to scroll.
Enable reduced motion and navigate between selections.

Browser regression setup uses the existing `TEST_DATABASE_URL` administrator
connection and creates/drops a separate database per test. Run `uv run playwright
install chromium` once, then `uv run pytest tests/test_web_report.py`. Never point
manual evidence submissions at a database containing data you need to preserve.

### Compact comparison

Select a control, choose Compare variants, and use the keyboard to select Before
and After. Submit, bookmark, and refresh; both selections should persist. Verify
an unknown or other-control variant shows an error, and an empty registered
variant shows no evidence and no common population, not agreement.

With A containing Z/X/Y at 90/80/60 and B containing X/Y at 80/60, expect X/Y
at ranks 1/2 on both sides, unchanged movement, and Z excluded as absent from B.
With A ranks 1/1/1/4 and B ranks 1/2/2/2, the first row's two rank-1 colors must
differ because the tie sizes differ. Movement must have no semantic color.
Inspect desktop and narrow viewports: complete bordered rows remain horizontally
scrollable with model identifiers visible; keyboard focus reaches the scroll area.


### Single-variant details

Scores and Evidence start collapsed beneath the grid and diagnostics. Tab to each
summary and press Enter or Space. Check six-decimal percentages, exact counters,
N/A for unavailable metrics, and matching grid/detail rank colors and warnings.
Submit evidence after loading the page, then open details: values must remain
unchanged until refresh. At 375px width, focus each table region and scroll right
to read full long identifiers and counters. Check that diagnostics stay visible
when both disclosures are closed.

### Paired comparison details

Open both disclosures using the keyboard. For stationary scores 90 to 50,
10 to 50, and 90 to 90, expect -40.000000, +40.000000, and +0.000000 pp.
Check each metric's adjacent Before/After headers and actual variant identifiers.
Compare each detail rank and color with its compact row. Excluded tables retain
available percentages and exact counters, including 9007199254740993, but never
supply comparison ranks or changes. Check absent values show N/A and measured
zero shows 0. Repeat with an empty common population.

Submit new evidence after loading the report, then open disclosures. No request
or value change should occur until refresh. Inspect at desktop and 375px widths;
focus and horizontally scroll each bordered table to reach all paired columns.
Check warnings and exclusion reasons remain visible with disclosures closed.

### Integrated parity and concurrent evidence

Run `uv run pytest` with `TEST_DATABASE_URL` pointing at a disposable PostgreSQL
administrator database, then `uv run mypy src tests migrations`. The browser
matrix checks all six tied-group midpoint examples above by model and condition
in compact and detail ranks, for standalone and paired reports. Repeat keyboard
scrolling at 375px and 240px with reduced motion enabled.

For precision parity, submit equal maximum signed 64-bit holding counters,
AU=1000000000000, and UA=1000000000000 for A or 1000000000001 for Z.
Export `/controls/<control>/data.csv` and run `haa-report view evidence.csv v
--details`. Both displayed stationary scores are 50.000000, but Z ranks 1 and
A ranks 2. The browser must retain those ranks and all counter digits.

The concurrent browser regression alternates public writes to variants a then b.
Each write adds one to all four counters. Every report must show four identical
counters within each variant, a equal to b or b+1 across variants, 50.000000
scores, ranks 1/1, unchanged movement, and no diagnostic warnings. Successive
reports must observe progress. This is a repeatable externally observable
consistency check during writes, not a forced database interleaving or proof of
snapshot isolation. Separate public writes are separate commits; a=b+1 is valid.
