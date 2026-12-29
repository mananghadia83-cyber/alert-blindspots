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

## 2026-12-29: milestone 2, known events
**Done:** rebuilt the real afterglow ZTF21aagwbjr, simulated AT2017gfo from Villar et al. 2017, saved real SDSS answers, added a "caught" check for whole events.

**Correction:** planning said the filter catches ZTF21aagwbjr. That probe used a stand-in SDSS that found nothing. With real SDSS answers the filter misses it.

**Found:**
- ZTF21aagwbjr meets every light-curve condition on its third alert (0.54 mag/day) but is rejected because SDSS lists galaxies within 5 arcsec. With SDSS unreachable it is caught.
- A synthetic event passes on empty sky and is rejected on a confirmed SDSS galaxy. This makes the SDSS finding reproducible.
- Simulated AT2017gfo is caught 20/20 times at one-night and two-night cadence, 8/20 at three nights.
- With a neighbour of magnitude 17 or brighter it is caught 0/20 times on the two-night schedule.

**Failed or limited:**
- CDS had no page at the addresses tried for the Villar table, so it is read from the arXiv PDF.
- No ZTF neighbour brightness was found for AT2017gfo's position.
- How often the SDSS step rejects real events is not measured.

**Next:** milestone 3, one type of damage at a time, starting with whole nights. Each needs a source for its size. The real ZTF21aagwbjr history contains a 16-day gap in visits, a useful precedent. Because SDSS rejects the real event, its damage tests must use the "SDSS unreachable" condition and say so.

## 2026-12-29: milestone 3, damage
**Done:** removed whole nights, removed single readings, delayed the history, enlarged errors. Sizes come from ZTF papers and Fink's real test histories. Sampled SDSS at 400 random positions.

**Found:**
- Lost nights cause many misses (88 of 178), but the filter never rejected usable data in those cases.
- One lost reading: 54 of 402 missed. In 27, only different bands were left.
- Realistic delays never cause a miss. Errors twice as large rarely do (5 of 1,320).
- 38 of 400 random positions (9.5%) have an SDSS galaxy within 5 arcsec, enough for a rejection.

**Failed or corrected:**
- The first version of the miss explanations blamed the filter when the later point was too faint to send an alert. Fixed before reporting.
- Parallel SDSS requests were blocked. Replaced by slower combined queries.

**Next:** STOP. The owner decides on docs/GO_NO_GO.md before milestone 4.

## 2026-12-29: milestone 4, smallest change (refocused)
**Decision:** the owner approved refocusing on galaxies and neighbour light.

**Done:** exact search for the fewest lost readings, brute-force check, neighbour brightness limits, distance to a listed object, controls, real transients and merger offsets.

**Found:**
- One lost reading flips 27 of 66 simulated events. Brute force agrees in 65 of 65 checked.
- A neighbour of median magnitude 16.7 to 18.2 flips an event with nothing else changed.
- A listed galaxy within 5 arcsec flips it. A code 2 object does not.
- Real transients: 2 of 7 covered by SDSS are rejected, 1 purely because of the galaxy code.
- 36% of mergers at 200 Mpc would fall within 5 arcsec of their galaxy's centre, 7% at 40 Mpc.

**Failed or limited:**
- Fink's class search did not give confirmation we could check, so it was not used.
- The CDS file server returned errors, so tables are read from arXiv PDFs.
- 7 real events are too few for a rate.

**Next:** milestone 5, the report: before-and-after light curves, exact failed conditions, how often across many simulated events, limitations.

## 2026-12-29: milestone 5, report
**Done:** docs/REPORT.md, six before-and-after examples with the exact failed condition, 8,000 simulated events, eight figures.

**Found:**
- Weather hides 243 of 588 caught events with nightly visits, a listed galaxy 107, camera gaps 89, poor-night errors 13.
- In no weather miss did the filter reject a usable pair of points.
- Beside a magnitude 18 neighbour 71% are missed; at magnitude 20, 2 of 588.

**Failed on the way:**
- The first larger-errors example was already missed before damage. The code now refuses such examples.
- At one start time, none of 1,000 random draws flipped the event, so another start time was used.

**Not done:** false alarm rate, other kilonova models, a run on a real Mac, contact with Fink.

**Next:** the owner decides whether to share it with Fink.
