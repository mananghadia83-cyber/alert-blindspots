# Go or no-go after milestone 3

**Question:** is there a realistic, interesting weakness here?

**Short answer:** no-go for "missing data breaks the filter" as the main story. Go for a changed milestone 4 built around the filter's SDSS step and its use of neighbour light. The owner decides.

Numbers come from `results/damage.json` and `results/known_events.json`. All kilonova events are **simulated**. The afterglow is **real** and tested while pretending SDSS is unreachable, because the filter already misses it otherwise.

## What each damage did

| Damage | Realistic size and source | Simulated events | Real afterglow | Verdict |
|---|---|---|---|---|
| One night removed | Weather: 260 good nights a year assumed, so about 29% lost (Masci et al. 2019) | 88 of 178 trials missed | 2 of 2 | Expected. In every miss the needed data did not exist or was too faint to send an alert |
| One reading removed | Camera gaps: 13.3% of the field (Bellm et al. 2019) | 54 of 402 missed | 2 of 3 | Partly interesting. In 27 of the 54, two alerts more than 0.5 day apart remained, but in different bands |
| Late history | 8.5 minutes median, 12.6 at the 95th percentile (Masci et al. 2019) | 0 missed at both sizes, and 0 at 1 hour or 1 day | same | No weakness |
| Larger errors, about 2 times | A poor night: 25th percentile of depth in Fink's real test histories | 5 of 1,320 missed | 1 of 20 | Very rare |
| Larger errors, about 6 times | A very poor night: 5th percentile | 131 of 1,320 missed | 14 of 20 | Exaggerated: such faint points would usually not be detected at all |

The 0.5-day and same-band rules are sensible tradeoffs. Objects have different colours, so comparing bands directly would create false fades. The ZTFReST paper already reports a miss caused by the 0.5-day rule.

## What is interesting

**1. The SDSS step rejects galaxies.**
- The filter removes SDSS codes 1, 3, 4 and 6. Its comment says 2 is galaxy. In the photometric list SDSS returns, 3 is galaxy.
- It rejects a real, confirmed afterglow that meets every other condition.
- At 400 random high-latitude positions in the SDSS area, 38 (9.5%) had a listed galaxy within 5 arcsec. In 33 of them there was no star.
- Kilonovae happen in or near galaxies, so the true rate should be higher. We have not measured it.
- When SDSS fails to answer, the filter keeps the event, so the outcome depends on whether a website is up.

**2. Neighbour light hides the fade.** On the two-night schedule, the simulated kilonova is caught 20/20 times with a magnitude 20 neighbour and 0/20 at magnitude 17 or brighter. This may be deliberate, since the same formula is right for variable stars.

Both concern events near galaxies, which is where kilonovae are expected.

## Why this could still be wrong
- Fink may know about this or have reasons we cannot see. We have not asked.
- SDSS covers only part of the sky, so the first effect does not apply everywhere.
- We have one real event. One example shows it can happen, not how often.
- The simulation uses one kilonova. At twice the distance it was caught only with nightly visits (18 of 20 start times).

## Suggested milestone 4
1. Search for the smallest change that flips caught to missed, over: distance to a listed galaxy, neighbour brightness, and removed readings. Check against brute force.
2. Control: an event on empty sky with a faint neighbour and nightly visits, which one removed reading should not flip. Here 0 of 192 did.
3. Before that, measure the SDSS effect on real confirmed transients instead of random sky.

## Decision and follow-up
The owner chose to refocus milestone 4 on galaxies and neighbour light.

The first check weakened the case a little. Among 7 real extragalactic fast transients with SDSS coverage, only 1 is lost purely because of the galaxy code. The problem is real, but 7 events cannot give a reliable rate.
