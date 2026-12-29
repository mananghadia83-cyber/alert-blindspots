# How it works

The code has no comments by project rule, so the reasoning is here.

## Running Fink's code unchanged
`scripts/download_fink_filters.sh` fetches the commit in `FINK_FILTERS_COMMIT` into `external/` (not committed). `pinned_filter.py` refuses to run if that checkout is at another commit or if a tracked file was edited.

We call `perform_classification`, the pandas function that holds all the logic. The Spark function around it also sends Slack messages if webhook variables are set. Calling the inner function avoids that.

## Finding out why an alert failed
The filter only returns pass or fail plus the fade rate. Copying its conditions into our code would risk getting them subtly wrong. Instead we run one alert at a time and, at the moment the function returns, read its own local variables, such as `high_drb` and `new_detection` (`call_and_capture_locals`).

Three things are still worked out by us:
- The catalogue check, because the filter never stores it separately. We use the filter's own allowed list.
- Which light-curve step stopped the alert, from which local variables exist and what they contain.
- The 0.5-day limit, which is repeated in `diagnosis.py`.

Safeguards: the program stops if our basic-cut verdict disagrees with whether the filter went on to the light curve, or if one-at-a-time decisions differ from running all alerts together. Tests check that each reason is named correctly.

## Counting failures
An alert can fail several basic cuts, so counts add up to more than 329. The filter only looks at the light curve when all basic cuts hold, so light-curve reasons are unknown for the other alerts.

`alerts_failing_only_this_condition` counts alerts with one known reason. For a basic cut, that does not mean the alert would otherwise pass: its light curve was never checked.

## The SDSS check
The last step asks the SDSS website about nearby objects. Results could then depend on the network, so the baseline uses a stand-in that raises an error if the filter tries to call SDSS. It never does, because no alert gets that far.

If SDSS cannot be reached, the filter lets the event through. A test with a fake outage shows this.

## Matching Fink's data preparation
Fink joins past and current measurements with a Spark helper, `concat_col`. We do it in pandas. A test compares every value for all 329 alerts.

## Fink's own test
Fink's test launcher needs extra files from a full Spark install. We run the same test text from the filter file with our own Spark session. Fink's real production versions may differ from ours.

# Milestone 2: known events

## What "caught" means
An event is a series of alerts. It is caught if at least one alert passes, and missed if none does.

## Real event: ZTF21aagwbjr
Fink's API gives 3 public alerts plus the non-detections before them. For each alert we rebuild the history from the previous 30 days.

- The first alert already says 4 prior detections, so ZTF had data that is not public. Our history has only the public points and may differ from what other users saw.
- `jdstarthist` and `ndethist` are kept exactly as ZTF sent them.
- The first alert's catalogue label is `gammaBurst`, which is not on the filter's allowed list. It would fail anyway, having one detection.

## SDSS answers
`data/sdss_responses.json` holds real answers saved from the same `astroquery` call the filter makes. A position that was never saved raises an error instead of quietly passing. We also ran the real afterglow against live SDSS once, with the same outcome.

SDSS lists four entries for the galaxy near ZTF21aagwbjr, about 3.6 arcsec away and magnitude 22. They look like repeat observations of one object. We do not claim it is the host galaxy.

SDSS has two numbering schemes. Its photometric catalogue uses 3 for galaxy and 6 for star. The filter's comment describes a different list, where 2 is galaxy. The query returns the photometric one.

## Simulated event: AT2017gfo
1. Take the g and r rows of Villar et al. 2017, Table 3. Keep detections the authors marked `*` only, which drops upper limits and flagged outliers.
2. Use the phase column (days since merger), because one SkyMapper row has an MJD that disagrees with its phase by one day.
3. Many telescopes measured the same moment and disagree slightly. Points less than 0.1 day apart are grouped and replaced by their median.
4. Draw straight lines between groups. Never go beyond the published times, so the simulation starts 0.485 days after the merger.
5. Visit in g then r, 0.0386 days apart, the median spacing in the real ZTF21aagwbjr history.
6. Error bars follow from ZTF's typical depth: 20.8 in g and 20.6 in r at 5 sigma. Compared with the three real measurements they agree within 30%.
7. A point at 5 sigma sends an alert. A point at 3 to 5 sigma only appears in the history.

Assumed, not measured: `drb` 0.99, `classtar` 0.9, catalogue label "Unknown". The default neighbour brightness (22.8 in g, 21.8 in r) is copied from ZTF21aagwbjr, because no ZTF value was found for AT2017gfo's position.

Limits:
- AT2017gfo is unusually close (about 40 Mpc). Most kilonovae would be much fainter.
- Its galaxy is bright, so the default faint neighbour is optimistic.
- No random noise is added yet. Milestone 3 does that as a type of damage.
- Small differences between telescope filters are ignored.
- The start times are an even grid, not random draws.

## Why three nights often fails
By the second visit the simulated kilonova is often too faint for ZTF. That is a limit of the telescope and schedule, not of the filter's logic.

## Hidden warning
Fitting a line through two points gives no uncertainty, so SciPy warns each time. The filter never uses that uncertainty to decide. The command line hides this one warning.
