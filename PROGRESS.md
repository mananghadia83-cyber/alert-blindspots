# Progress

## 2026-12-29: planning
**Done:** read the filter, searched for similar projects, probed the original function with throwaway scripts that are not in this repo.

**Found, not yet reproducible from this repo:**
- The filter adds the nearest reference source's light before measuring the fade. A synthetic 0.6 mag/day fade passed with a magnitude 20 source and failed with a magnitude 19 one. May be deliberate.
- The filter rejects SDSS types 1, 3, 4 and 6. A live query returned photometric types, where 3 means galaxy, but the filter's comment says 2 means galaxy. Not yet tested end to end. Not proven to be a bug.
- The filter caught the real afterglow ZTF21aagwbjr (not a kilonova) on its third alert in Fink's API, with exactly two r-band points. The history was rebuilt from that API, so it may differ from the original alert.
- The ZTFReST paper (Andreoni et al. 2021, arXiv:2104.06352) says its pipeline missed ZTF21aaeyldq because its detections spanned less than 0.5 day. That makes the 0.5-day rule a known tradeoff.
- No existing tool found that searches for the smallest damage that flips an alert filter. The GitHub search returned nothing even for obvious terms, so this is weak evidence.

## 2026-12-29: milestone 1, baseline
**Done:** pinned environment, download script, unmodified filter run on Fink's 329 real test alerts, reason for every failure, Fink's own Spark test.

**Found:** 0 of 329 pass, matching Fink's test. 323 fail a basic cut. 6 reach the light-curve check: 5 lack two same-band detections, 1 spans 0.5 days or less.

**Failed or limited:**
- Fink's Spark test crashed on Java 21. It passes on Java 17.
- Creating the GitHub repo from the session was refused, so the owner created it.
- Not run on a Mac yet.

**Next:** milestone 2. Rebuild ZTF21aagwbjr as a reproducible real event, trace AT2017gfo photometry to its original publication, and decide what reference brightness to use.
