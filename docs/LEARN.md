# Learn

## Alert
A message saying "something changed here". It holds the newest measurement and about a month of history. Example: the 329 real alerts in the test data come from 213 objects, because one object can send many alerts.

## Magnitude
Brightness on a backwards scale: **bigger means fainter**. One magnitude is about 2.5 times in brightness. Example: going from 18 to 19 means fading.

## Fade rate
How many magnitudes are lost per day. The filter fits a straight line through same-band points and needs a slope above 0.3. Example: 18.0 on Monday and 18.8 on Tuesday is 0.8 per day. That passes, if the background is faint.

## Band
A colour filter in front of the camera. ZTF mostly uses green (g, code 1) and red (r, code 2). Objects have different brightness in each colour, so the filter only compares like with like. Example: one g point and one r point count as fewer than two same-band detections.

## Kilonova
The glow after two neutron stars, or a neutron star and a black hole, collide. It fades within days, which is why the filter wants young, fast-fading events. Passing the filter only makes something a candidate.

## Difference image
Today's image minus an older reference image. What remains is the change. `isdiffpos` is `t` if the source is brighter than in the reference. 171 test alerts are dimmer, so they fail.

## drb
A machine-learning score from 0 to 1 for "is this a real source or a camera glitch?". The filter needs more than 0.9.

## classtar
A score for how point-like the source looks. A distant explosion looks like a point, so the filter needs more than 0.4.

## jdstarthist and ndethist
`jdstarthist` is the time of the first known detection. `ndethist` is how many detections there have been. Times are Julian dates, which simply count days. Example: first seen at day 100 and now day 105 is 5 days, which is too old. If we later delete the first detection, we must update both.

## Galactic plane
The crowded band of the Milky Way. Many flaring stars live there and look like fast events, so the filter ignores 10 degrees either side.

## Why "0 pass" is a weak test
A broken filter that always says no would also give 0. That is why we also need events that should pass (a positive control).

## Pinning
Fixing the exact version of code and libraries, so the same command gives the same answer later. Example: `FINK_FILTERS_COMMIT` and `uv.lock`.

# Milestone 2

## Gamma-ray burst afterglow
Light left behind by a very energetic explosion. Like a kilonova it fades within days, so it is a fair real test of a "fast fading" filter. Example: ZTF21aagwbjr. It is not a kilonova.

## AT2017gfo
The best-observed kilonova, seen in August 2017 after gravitational waves arrived from two merging neutron stars. ZTF was not running yet, so we ask "what would ZTF have seen?". That makes our version simulated, even though the brightness values are real.

## Cadence
How often a telescope returns to the same place. Example: with visits every three nights, our simulated kilonova is caught at only 8 of 20 start times.

## 5 sigma
The signal is five times larger than the noise. ZTF sends an alert at about this level. A fainter object is less certain, so its error bar is bigger.

## Upper limit
"We looked and saw nothing brighter than this." It is not a measurement, so it must not be used as one.

## Reference source and dilution
The filter adds the light of the nearest object in the old image. Adding a constant bright light makes a change look smaller. Example: switching off a candle is obvious in a dark room and barely visible next to a floodlight.

## SDSS
A large catalogue of stars and galaxies. The filter uses it to reject events sitting on known stars. A number like 3 means nothing without knowing which list it comes from: in one SDSS list 3 is a galaxy, but the filter's comment uses another list.

## Control
A comparison that differs in one way only. Example: the same synthetic event passes on empty sky and fails on a galaxy, so the position is what made the difference.

# Milestone 3

## Damage and flips
We take an event the filter catches, spoil the data in one realistic way, and check again. If caught becomes missed, that is a flip.

## Missing data versus a blind spot
If the only useful night was cloudy, no filter could succeed. That is not a blind spot. A blind spot is when enough information remains and the filter still says no. Example: of 54 misses after losing one reading, 27 still had two alerts over 0.5 day apart, but in different bands.

## Alert threshold
ZTF only sends an alert at 5 sigma. A 3 to 5 sigma detection can appear in a later alert's history but does not trigger the filter by itself. Example: a kilonova's second green point is often this faint, so the filter is never run on it.

## Chip gaps
The camera is a mosaic of detectors with gaps between them. An object landing in a gap is not measured in that image.

## Latency
The delay between taking the picture and sending the alert, usually about 8.5 minutes. The filter compares observation times, not arrival times, so this delay does not matter.

## Random seed
A starting number that makes "random" choices repeat exactly. Example: anyone running our code gets the same 1,320 error trials.

## Fail-open
When a check breaks, a system can say yes or no by default. The filter says yes if SDSS is down. That avoids losing events but lets stars through.

# Milestone 4

## Smallest change (counterfactual)
"What is the least that would have to be different for the answer to change?" Example: for 27 of our 66 simulated events, losing one particular reading is enough.

## Brute force
Trying every possibility. Slow but hard to get wrong, so it is a good check on a clever method. Example: 10 readings have 1,024 combinations.

## Bisection
Finding a switching point by halving. Example: caught with a magnitude 23 neighbour, missed at 12, so try 17.5, and so on. It needs a single switching point, which is why we also check a grid.

## Arcsecond
A tiny angle: 1/3600 of a degree. The same angle covers more real distance farther away. Example: 5 arcsec is about 1 kpc at 40 Mpc but about 5 kpc at 200 Mpc. So distant events look closer to their galaxies and are rejected more often.

## Mpc and kpc
Distances. 1 kpc is about 3,260 light years. 1 Mpc is 1,000 kpc. AT2017gfo was about 40 Mpc away.

## Short gamma-ray burst
A flash of gamma rays lasting under about two seconds, usually from merging neutron stars. Kilonovae come from the same mergers, so these bursts show where kilonovae should appear.

## Small samples
1 of 7 is 14%, but one more or fewer event would change it a lot. We report the count, not a rate.

# Milestone 5

## Even in volume
Space grows fast with distance. Example: going from 100 to 200 Mpc doubles the distance but gives 8 times the volume, so about 8 times the events. Most kilonovae are therefore far and faint.

## Conditional numbers
"107 of 588 are missed" is about events that were caught before, and only if the galaxy is listed. Drop either condition and the sentence is wrong. Always say "of what" and "if what".

## Sampling range
If we drew new random events, the result would move a little. For 107 of 588 (18%), the 95% range is about 15% to 22%. It does not include wrong assumptions, which could matter more.

## Selection effect
We chose examples because they flip. They show how a miss happens, not how often. The population shows how often.
