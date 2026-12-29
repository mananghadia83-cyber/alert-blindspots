# alert-blindspots

Goal: find the smallest realistic data problem that makes an astronomical alert filter miss an event it would otherwise catch. The owner is a CS undergrad new to astronomy who must be able to defend every result. Explain in plain English.

## Status
All 5 milestones done. The report is docs/REPORT.md. See PROGRESS.md.

## Target
`perform_classification` in `fink_filters/ztf/livestream/filter_rate_based_kn_candidates/filter.py`, at the commit in `FINK_FILTERS_COMMIT`. Do not start with `filter_kn_candidates`: its precomputed ML score would have to be recalculated after every change.

## Rules
- Never invent data, results or citations. If something fails, say so.
- Run Fink's original code, pinned. Do not rewrite it.
- Label every event real, simulated or synthetic everywhere it appears.
- A real alert that passes is only a candidate, not a confirmed kilonova.
- When removing a detection, update dependent fields such as jdstarthist and ndethist. Explain any choice that is not obvious.
- Every type of damage needs a realistic cause and a source for its size.
- A missed event may be a deliberate tradeoff. Do not call it a bug without evidence.
- No comments or docstrings in code. Use clear names and put explanations in docs/.
- Python, pytest, fixed random seeds, pinned environment that works on Apple Silicon. If Spark is a problem, call the pandas function directly.

## Decisions approved in the plan
- "Missed" means no alert from the event passes, not just one alert failing.
- Save SDSS responses so tests are repeatable.
- Report reference-light dilution and the SDSS type codes separately from data damage. Vary the reference brightness in milestone 2.
- The filter's SDSS step rejects the real afterglow, so damage tests on it use `UnreachableSdss` and must say so. The simulated kilonova uses the saved SDSS answer.
- Real evidence for the galaxy problem is small (1 of 7). Always give the count, never a bare percentage.

## Milestones
1. Baseline: run the unmodified filter on Fink's test data, match its tests, report why alerts fail.
2. Known event: find or build an event the filter catches. Cite the source.
3. Damage, one type at a time: whole nights first, then single missing readings, late alerts, larger brightness errors. Then STOP and give an honest go/no-go.
4. Search, only after the owner approves: smallest damage that flips caught to missed, checked against brute force, with a control that should not flip.
5. Report: before-and-after light curves, exact failed condition, how often it happens across many simulated events, limitations.

After each milestone, summarise in plain English and ask the owner 3 questions to check understanding.

## GitHub
- Small commits with clear messages. Push after each working step, only when tests pass.
- Never commit secrets or large data files. Use a download script.
- Never force-push, make the repo public, contact Fink, or open issues or pull requests. The owner does those.

## Keep updated
CLAUDE.md (rules and status), PROGRESS.md (date, done, found, failed, next), docs/LEARN.md (new ideas with an example), README.md (only reproducible results).

## Commands
`uv sync`, `./scripts/download_fink_filters.sh`, `uv run alert-blindspots baseline`, `uv run alert-blindspots known-events`, `uv run alert-blindspots damage`, `uv run alert-blindspots search`, `uv run alert-blindspots population`, `uv run alert-blindspots cases`, `uv run alert-blindspots figures`, `uv run pytest`. Spark tests need Java 17 through JAVA_HOME.
