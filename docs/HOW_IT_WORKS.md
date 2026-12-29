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
