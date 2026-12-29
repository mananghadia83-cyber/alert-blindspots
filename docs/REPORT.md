# When does Fink's fast-fading kilonova filter miss an event?

**Filter tested:** `perform_classification` in `filter_rate_based_kn_candidates`, from fink-filters commit `c49a4b5`, run unchanged.

**Labels:** *real* means observed. *Simulated* means the measured light of the kilonova AT2017gfo, re-observed on an invented schedule. *Synthetic* means made up, such as a neighbour we placed ourselves.

An alert that passes is only a candidate, not a confirmed kilonova.

## Main findings

1. **A listed galaxy within 5 arcsec is enough to hide an event.** The filter rejects SDSS code 3, which means galaxy in the list SDSS returns. The filter's own comment says galaxy is 2. This removes one real afterglow that meets every other condition. In simulation it would cost 107 of 588 events that are otherwise caught with nightly visits, if every host galaxy is listed in SDSS.
2. **A bright neighbour hides the fade.** The filter adds the neighbour's light before measuring the fade. Beside a magnitude 18 neighbour, 71% of otherwise caught events are missed with nightly visits. At magnitude 20 or fainter, almost none are.
3. **Lost nights cause the most misses, but the filter is rarely to blame.** The data it needs was mostly not there, or was too faint to send an alert.

We do not call either of the first two a bug. Both could be deliberate, and we have not asked Fink.

## Examples: before and after

In these plots, up is brighter. Hollow points are too faint to send their own alert, so the filter only sees them if a later alert carries them. All simulated examples use one event and one start time, chosen because the change flips it.

### 1. Real: afterglow near a galaxy
![Real afterglow ZTF21aagwbjr, caught when SDSS is unreachable and missed when SDSS answers](figures/real_afterglow_near_galaxy.png)

ZTF21aagwbjr is a confirmed gamma-ray burst afterglow, not a kilonova. It fades at 0.54 mag/day.

**Failed condition:** an SDSS object of a rejected type (1, 3, 4 or 6) lies within 5 arcsec. Here it is a galaxy 3.6 arcsec away.

The filter keeps events when SDSS does not answer. So "before" shows what happens if the SDSS website is down, and "after" shows normal behaviour.

### 2. Simulated: same effect, only the galaxy changed
![Simulated kilonova, caught on empty sky and missed 3 arcsec from a galaxy](figures/simulated_near_galaxy.png)

**Failed condition:** same as above. The light curve is identical, so the galaxy alone causes the miss.

### 3. Simulated: bright neighbour
![Simulated kilonova, caught beside a faint neighbour and missed beside a magnitude 17 one](figures/simulated_bright_neighbour.png)

**Failed condition:** the measured fade is not above 0.3 mag/day. It drops from 0.80 to 0.13, though the event itself fades exactly as before.

### 4. Simulated: one lost reading
![Simulated kilonova, missed after losing one r-band reading](figures/simulated_lost_reading.png)

**Failed condition:** no alert has two detections in its own band. The two bands cannot be compared directly, because objects have different colours. This rule is sensible.

### 5. Simulated: one lost night
![Simulated kilonova, missed after losing its second night](figures/simulated_lost_night.png)

**Failed condition:** no alert has two detections in its own band. There are two r-band points left, but the later one is too faint to send an alert, so the filter never sees the pair.

### 6. Simulated: larger errors
![Simulated kilonova twice as far away, missed after errors twice as large](figures/simulated_larger_errors.png)

**Failed condition:** the measured fade is not above 0.3 mag/day. This is a rare case we searched for: 7 of 200 random draws flip this event.

## How often it happens

We drew 4,000 simulated events for each schedule, spread evenly through space from 20 to 200 Mpc, with random start times. Then we damaged only the events the filter caught.

| | Visited every night | Visited every two nights |
|---|---|---|
| Caught before damage | 588 of 4,000 | 121 of 4,000 |

Most of the uncaught ones are simply too far away. None beyond 140 Mpc were caught, even with nightly visits.

![Share of caught simulated events that each problem hides](figures/miss_fractions.png)

| Problem | Every night: missed | Every two nights: missed |
|---|---|---|
| Nights lost to weather | 243 of 588 | 50 of 121 |
| Galaxy within 5 arcsec, if listed | 107 of 588 | 14 of 121 |
| Readings lost in camera gaps | 89 of 588 | 22 of 121 |
| Errors of a poor night | 13 of 588 | 0 of 121 |
| Normal brightness errors | 3 of 588 | 0 of 121 |
| Weather, gaps, normal errors and galaxy together | 360 of 588 | 81 of 121 |

95% sampling ranges are in `results/population.json`. They cover only the luck of the draw, not whether our assumptions are right.

**Whose fault?** In none of the 293 weather misses did the filter reject a usable pair of points. The larger-error misses are the filter's: it had the data, but the errors flattened the fade.

![Share of caught simulated events missed beside neighbours of each brightness](figures/neighbour_brightness.png)

We show neighbour brightness as a curve because we have no measured distribution of neighbour brightness for kilonovae.

## Where the sizes come from

| Problem | Size used | Source |
|---|---|---|
| Weather | 28.8% of nights lost | 260 good nights a year assumed in Masci et al. 2019 |
| Camera gaps | 13.3% of readings lost | Bellm et al. 2019 |
| Normal errors | Random shifts the size of the simulated errors | ZTF depth in Bellm et al. 2019 |
| Poor night | Errors 1.96 times larger | 25th percentile of depth in Fink's real test alerts |
| Galaxy distance | Offsets of 83 real short gamma-ray bursts | Fong et al. 2022 |

## Smallest change

From milestone 4, on 66 simulated events that are caught undamaged:
- one lost reading is enough for 27 of them
- a neighbour of about magnitude 17 to 18 is enough with nothing else changed
- a galaxy flips the event within 5 arcsec and not beyond, because the filter searches that radius

The reading search agrees with brute force on all 65 events small enough to check. Controls did not flip.

## Limitations

- **One kilonova.** Every simulated event has the light of AT2017gfo, only dimmed by distance. Others may fade faster or slower.
- **Simple dimming.** We ignore dust, redshift and time stretching, which are small at these distances but not zero.
- **The galaxy number is conditional.** It assumes the host is listed in SDSS. SDSS covers only part of the sky, which lowers the real number. We count only the galaxy's centre, so other listed objects nearby would raise it.
- **Real evidence is small.** Of 7 classified extragalactic fast transients with SDSS coverage, the SDSS step rejects 2, and only 1 purely because of the galaxy code.
- **Offsets are borrowed.** Short gamma-ray bursts are much farther away than our events, and some offsets are uncertain by several kpc.
- **Regular schedules.** Real ZTF visits are irregular, and bad weather comes in runs. We lose nights independently.
- **Other checks are assumed to pass.** Simulated alerts get good image-quality scores and an allowed catalogue match. We did not test those failures.
- **No false alarm test.** Relaxing the galaxy or neighbour rule would let in more unwanted alerts. We did not measure how many, so we cannot say the rules should change.
- **One version.** Results apply to this commit only.

## Questions worth asking Fink
1. Was the SDSS step meant to reject galaxies, or was the code list mixed up?
2. Is adding the neighbour's light intended for events near galaxies?
3. Is it intended that events pass when SDSS does not answer?

## Reproduce

```bash
uv run alert-blindspots cases
```

```bash
uv run alert-blindspots population
```

```bash
uv run alert-blindspots figures
```
