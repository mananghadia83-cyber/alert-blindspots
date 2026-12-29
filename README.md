# alert-blindspots

**What is the smallest realistic data problem that makes a telescope alert filter miss an event it would otherwise catch?**

Sky surveys send out far more alerts than people can read, so software filters decide which ones astronomers look at. If a filter drops a fast-fading event, the chance to study it may be gone. This project takes events a filter catches, damages the data in realistic ways, and finds the smallest change that turns a catch into a miss.

It tests one filter: `filter_rate_based_kn_candidates` from [Fink](https://github.com/astrolabsoftware/fink-filters), which looks for kilonova candidates in alerts from the Zwicky Transient Facility (ZTF). Fink's code runs **unchanged**, pinned to commit `c49a4b5`.

> **Status:** independent student project. The findings below are possible blind spots, not confirmed bugs. Fink has not reviewed them.

**[Read the full report](docs/REPORT.md)** for before-and-after light curves and the exact condition that failed in each example.

## Main findings

### 1. The filter may be rejecting galaxies by mistake

The filter rejects an event if SDSS lists an object of type 1, 3, 4 or 6 within 5 arcseconds. SDSS has two numbering systems that look alike:

| Code | Image type (`PhotoType`) | Spectrum class (`SpecClass`) |
|---|---|---|
| 2 | not a galaxy | galaxy |
| **3** | **galaxy** | quasar |
| 6 | star | late-type star |

The comment in the filter lists the **spectrum** classes. The query returns the **image** type. So code 3, described in the comment as a quasar, matches galaxies, and kilonovae happen in or near galaxies.

- In simulation, a galaxy within 5 arcseconds would hide **107 of 588** caught events, if SDSS lists it.
- In real data, of 7 classified extragalactic fast transients covered by SDSS, 2 are rejected, and **1** purely because of the galaxy code.

Whether this is intended is a question for the Fink developers.

### 2. A bright neighbour hides the fade

The filter adds the light of the nearest catalogued source before it measures how fast the event fades. Beside a magnitude 18 neighbour, **71%** of caught events were missed with nightly visits. Beside a magnitude 20 neighbour, 2 of 588 were. This may be a deliberate choice.

### 3. Weather causes the most misses, and that is not the filter's fault

Lost nights hid **243 of 588** caught events. In those cases the data the filter needs was missing, or too faint to send an alert.

## How often each problem causes a miss

4,000 simulated events per schedule, at 20 to 200 Mpc. Only events caught before damage are counted.

| Problem | Nightly visits | Visits every two nights |
|---|---|---|
| Nights lost to weather | 243 of 588 (41%) | 50 of 121 (41%) |
| Galaxy within 5 arcsec, if SDSS lists it | 107 of 588 (18%) | 14 of 121 (12%) |
| Readings lost in camera gaps | 89 of 588 (15%) | 22 of 121 (18%) |
| Errors of a poor night | 13 of 588 (2%) | 0 of 121 (0%) |
| Weather, gaps, normal errors and galaxy together | 360 of 588 (61%) | 81 of 121 (67%) |

## The smallest change that causes a miss

Across 66 caught simulated events:

| Readings lost | Events |
|---|---|
| One is enough | 27 |
| Two are needed | 17 |
| Three or more are needed | 22 |

## How it works

1. **Baseline.** Run the original filter on Fink's own test data. Fink's test passes, and 0 of 329 real alerts in that data pass this filter.
2. **Known events.** Simulate a kilonova from published measurements of AT2017gfo, and check a real event, ZTF21aagwbjr.
3. **Damage.** Remove nights, remove readings, delay history and enlarge errors, one type at a time.
4. **Search.** Find the smallest damage that flips a catch to a miss.
5. **Frequency.** Repeat over thousands of simulated events to see how often each problem matters.

### Why the results can be checked

- The search matched brute force on all 65 events small enough to test exhaustively.
- Controls that should not flip the result did not.
- 113 automated tests, fixed random seeds and pinned packages.
- Every event is labelled real, simulated or synthetic.

## Limitations

- Every simulated event copies one kilonova, AT2017gfo. Others may look different.
- Galaxy results assume SDSS lists every host galaxy, which pushes the number up. They count only the host's centre, not other listed objects nearby, which pushes it down. The real number could be lower or higher.
- The real-world evidence is small: 1 event of 7.
- Visit schedules are regular, and nights are lost independently of each other. Real weather comes in runs.
- False alarms were not measured, so these results do not show that the filter's rules should change.
- Passing the filter means "candidate", not a confirmed kilonova.

## Run it

Needs Python 3.11 and [uv](https://docs.astral.sh/uv/). Tested on Linux, not yet on macOS.

```
git clone https://github.com/mananghadia83-cyber/alert-blindspots
cd alert-blindspots
uv sync
./scripts/download_fink_filters.sh
uv run pytest
```

## Sources

- AT2017gfo measurements: Villar et al. 2017
- Real fast transients: Andreoni et al. 2021
- ZTF survey and data: Bellm et al. 2019, Masci et al. 2019
- Distances of bursts from their host galaxies: Fong et al. 2022
- Object catalogue: SDSS DR17
- Code definitions: SDSS [PhotoType](https://cas.sdss.org/dr7/en/help/browser/constants.asp?n=DataConstants) and [SpecClass](https://skyserver.sdss.org/dr7/en/help/browser/enum.asp?n=SpecClass)
- Filter under test: [fink-filters](https://github.com/astrolabsoftware/fink-filters), Apache License 2.0

## Author

Manan Ghadia, Computer Science, Arizona State University
