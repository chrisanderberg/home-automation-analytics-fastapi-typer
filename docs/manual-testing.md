# Catalog inspection

Start the packaged service using [operations](operations.md), then run:

```sh
uv run haa-demo seed --url http://127.0.0.1:8000 --all --output workflow-output/demo
```

Open emitted URLs and run printed terminal commands for the same scenarios.
Compare compact and detail reports with the independent expectations printed
by the catalog and documented in the README.

- Overview: populated ranks, signed score changes, and paired movement.
- Ties: competition ranks and midpoint colors, all-tied and singleton cases.
- Diagnostics: absent combinations, unrankable reasons, one-direction warnings.
- Comparison populations: exclusions and empty common populations.
- Precision and layout: exact large counters, unequal scores rounded identically,
  and long identifiers at wide and narrow viewport widths.
- Empty: registered variants without evidence; an offline CSV cannot retain definitions.
- CLI-only: generate offline examples; service-wide operations skip them.

Inspect terminal commands interactively and redirected to files. Stop the service
and rerun saved CSV commands. Restart and verify before reseeding, then clean a
selected scenario and verify other scenarios remain.

Run `uv run python scripts/verify_compose.py` for disposable packaged verification.
HTTP checks do not replace browser inspection of the packaged process.
