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

# Milestone 3: damage

## Which events are damaged
Only events caught before damage, since a missed event cannot flip. Simulated ones use 20 start times at one, two and three nights between visits. "Twice as far" makes everything 1.5 magnitudes fainter, because AT2017gfo was unusually close. That ignores small redshift effects.

## Keeping fields consistent
- **Simulated:** alerts are rebuilt from the remaining observations, so `jdstarthist`, `ndethist` and the history all follow.
- **Real:** `ndethist` drops by one for each removed public detection that came earlier. `jdstarthist` stays, because it points to an earlier detection that is not public and that we did not remove.
- Removing a night also removes that night's non-detections and alerts.

## Sizes
- **Weather:** Masci et al. 2019 assume 260 good nights a year, so 1 - 260/365 = 28.8% are lost. We drop nights independently. Real bad weather comes in runs.
- **Single readings:** Bellm et al. 2019 give a fill factor of 86.7%, so 13.3% falls in gaps. As a check, 27.6% of visited nights in Fink's real test histories have only one band, for any reason including planning.
- **Late alerts:** Masci et al. 2019 give 8.5 minutes median and 12.6 at the 95th percentile. A late alert has the same content, and the filter never reads the clock, so pure delay changes nothing. We test the harsher case where recent history has not arrived. The sizes from 1 hour up are stress tests without a source.
- **Errors:** compared with the median, the 25th and 5th percentile depths in the real test histories are 0.73 and 1.97 magnitudes shallower. That makes errors 1.96 and 6.14 times larger. We add random shifts of that size and enlarge the stated errors.

Error tests keep the same detections, to change one thing at a time. In reality a much shallower night would lose the faint ones. The first error test (multiplier 1) adds normal noise.

The real histories cover 213 objects but only 48 different nights, and only objects that sent alerts, so they are a rough guide.

## Explaining a miss
We look at what was left, in this order:
1. A same-band pair over 0.5 day apart whose later point sent an alert: the filter had usable data and rejected it.
2. Such a pair, but only across bands.
3. A later detection too faint to send an alert, so the filter never ran on it.
4. Otherwise, too little data.

## SDSS random sky
400 random positions, seed 0, right ascension 130 to 230 and declination 5 to 55, which lies in the main SDSS area. One SQL query covers 40 positions, with pauses, because SDSS blocks rapid requests. For ZTF21aagwbjr this query and the filter's own call both returned four entries of type 3.

SDSS's refusal arrived as an error the filter catches and treats as "nothing nearby". So the filter could skip its star check if it asked too fast. We have not seen that happen in Fink's live system.

# Milestone 4: smallest change

## Why three separate answers
A lost reading, a brighter neighbour and a nearby galaxy have no common unit. Adding them into one score would need made-up weights. We report the smallest amount of each, plus how the neighbour limit moves when readings are also lost.

## Lost readings: the shortcut
Trying every combination grows very fast. The shortcut:
1. Find an alert that passes.
2. To stop it, at least one of its same-band points (or the alert itself) must go. Removing anything else only makes the event look younger or lowers its detection count, and both make passing easier.
3. Try each of those points, then repeat on what is left.
4. Allow 0 losses, then 1, then 2. The first success is the smallest.

Brute force instead tries every combination through a separate path. Several answers can tie, so the test asks whether ours is one of them. Events with more than 10 detections are too large to check.

## Neighbour brightness
We set the same neighbour magnitude in both bands and halve the interval until it is 0.05 magnitudes wide. That only works if there is a single switching point, so we also test every 0.25 magnitudes from 12 to 23. All 66 events agree.

In the results, the neighbour limit with 1 or 2 lost readings covers only events that survive those losses. Do not compare its median with the 0-loss median: the fragile events have dropped out.

## Distance to a galaxy
A stand-in SDSS holds one object, and we move the event away from it. The switch is at 5 arcsec because the filter asks for that radius. This confirms the behaviour rather than discovering it. The 0.1 arcsec grid gives 4.9, one step inside, because of rounding at exactly 5.

## Real transients
We use Table 2 of the ZTFReST paper because its classifications are published. Fink's own labels were tried first, but the returned rows had no confirmation we could check. We leave out 3 novae (inside nearby galaxies) and 1 of unknown type. "Covered by SDSS" means at least one SDSS object within 1 arcmin, which is a rough test.

These transients were found by a similar pipeline, so they are not a fair sample of all fast transients.

## Merger offsets
Fong et al. 2022 list 83 bursts with a distance from their galaxy's centre in kpc. Our copy gives the paper's median, 7.92 kpc. At each distance we count bursts closer than the length that 5 arcsec covers.

- It only counts the centre. Large nearby galaxies can have several SDSS entries, and unrelated galaxies add to it, so the real rate could be higher.
- It assumes the galaxy is in SDSS, which covers only part of the sky, so over the whole sky it is lower.
- Some offsets are uncertain by several kpc.

# Milestone 5: report

## The simulated population
We draw 4,000 events per schedule with a fixed seed. Distances are even in volume, so far events are much more common than near ones. The limits, 20 and 200 Mpc, are our choice: closer events are very rare, and the filter catches none past 140 Mpc. The share caught depends on that choice. The share of caught events that damage hides does not depend on the far limit.

Start times are spread over one visit gap, beginning at the earliest measured light of AT2017gfo.

## Damage
Same sizes as milestone 3, but each night or reading is lost by chance, not always exactly one. Only caught events are damaged, so every miss is caused by the damage.

"Together" applies weather, gaps and normal errors, then counts an event as missed if its galaxy is also within 5 arcsec.

## Galaxy separation
Each event gets a random offset from the 83 real bursts, turned into an angle at its distance. We do not draw a random viewing angle, because the published offsets are already as seen on the sky.

## Before and after examples
The code refuses an example unless the filter catches it before and misses it after. The larger-error example comes from trying random draws until one flips, which the report says.

"Exact condition" is the failure of the alert that got furthest through the filter. Earlier alerts of the same event often fail for lack of data.

The lines in the plots are the filter's own fit, read from its variables.
