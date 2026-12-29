# alert-blindspots

Telescopes such as ZTF send out an "alert" whenever something in the sky changes. Filters decide which alerts astronomers look at. This project looks for the smallest realistic data problem that makes a filter miss an event it would otherwise catch.

The first target is the rate-based kilonova filter from [fink-filters](https://github.com/astrolabsoftware/fink-filters) (Apache 2.0). We run Fink's original code at commit `c49a4b57798eee0e8daa8f18921cc67ab0206b31` and never edit it.

**Status:** milestone 1 of 5 is done (baseline). No damage has been tested yet, so there is no blind spot to report.

## Run it

You need [uv](https://docs.astral.sh/uv/) and git.

```bash
uv sync
```

```bash
./scripts/download_fink_filters.sh
```

```bash
uv run alert-blindspots baseline
```

```bash
uv run pytest
```

Two tests use Spark and need Java 17. With another Java version they are skipped and pytest says so. On a Mac with Homebrew:

```bash
brew install openjdk@17
```

```bash
JAVA_HOME="$(brew --prefix openjdk@17)" uv run pytest
```

The environment is locked for Apple Silicon Macs and x86-64 Linux. So far it has only been run on Linux.

## Results so far

Data: the 329 **real** ZTF alerts (213 objects) that Fink ships in `datatest/regular`.

- **0 of 329 pass**, the same as the count in Fink's own test, which we also run.
- 323 fail at least one basic cut. The most common are: first detected 5 or more days ago (315), 20 or more prior detections (295), and a catalogue match that is not allowed (291). One alert can fail several.
- 6 reach the light-curve check. 5 have fewer than two same-band detections. 1 has two, but they span 0.5 days or less.

Because nothing passes, this data cannot show that the filter works on a real event. We only show that it accepts a made-up (**synthetic**) fading event. A known event is the job of milestone 2.

Full numbers: [results/baseline.json](results/baseline.json).

## Read more

- [docs/LEARN.md](docs/LEARN.md): the astronomy and code ideas in plain language
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): design choices and why
- [PROGRESS.md](PROGRESS.md): log of what was done, found and failed
