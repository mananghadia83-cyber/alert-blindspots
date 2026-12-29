from dataclasses import dataclass

from alert_blindspots.pinned_filter import run_filter_on_alert

BASIC_CUTS = {
    "real_bogus_score_too_low": "high_drb",
    "not_star_shaped": "high_classtar",
    "first_detection_5_or_more_days_ago": "new_detection",
    "20_or_more_prior_detections": "small_detection_history",
    "catalogue_match_not_allowed": None,
    "dimmer_than_reference": "appeared",
    "near_known_asteroid": "far_from_mpc",
    "near_galactic_plane": "awaw_from_galactic_plane",
}
FEWER_THAN_TWO_SAME_BAND = "fewer_than_2_same_band_detections"
FEWER_THAN_TWO_BRIGHT = "fewer_than_2_same_band_detections_brighter_than_mag_21"
BASELINE_TOO_SHORT = "same_band_time_span_0.5_days_or_less"
FADE_TOO_SLOW = "fade_rate_0.3_mag_per_day_or_less"
SDSS_REJECTED = "sdss_object_type_rejected"
BASELINE_DAYS = 0.5


class DiagnosisMismatch(RuntimeError):
    pass


@dataclass(frozen=True)
class Diagnosis:
    passed: bool
    rate: float
    failed_basic_cuts: tuple
    light_curve_failure: str | None

    @property
    def reasons(self):
        if self.light_curve_failure is None:
            return self.failed_basic_cuts
        return (*self.failed_basic_cuts, self.light_curve_failure)


def basic_cut_holds(internals, local_name):
    if local_name is None:
        return bool(internals["cdsxmatch"].isin(internals["keep_cds"]).iloc[0])
    return bool(list(internals[local_name])[0])


def find_light_curve_failure(run):
    internals = run.internals
    if run.passed:
        return None
    if sum(internals["m"]) < 2:
        return FEWER_THAN_TWO_SAME_BAND
    if sum(internals["mask_outliers"]) < 2:
        return FEWER_THAN_TWO_BRIGHT
    used_times = internals["jd_hist"]
    if not used_times[-1] - used_times[0] > BASELINE_DAYS:
        return BASELINE_TOO_SHORT
    if "no_star" in internals:
        return SDSS_REJECTED
    return FADE_TOO_SLOW


def diagnose(alert, sdss):
    run = run_filter_on_alert(alert, sdss)
    failed = tuple(
        reason
        for reason, local_name in BASIC_CUTS.items()
        if not basic_cut_holds(run.internals, local_name)
    )
    reached_light_curve = "m" in run.internals
    if reached_light_curve == bool(failed):
        raise DiagnosisMismatch(f"{alert['objectId']}: basic cuts disagree with the filter")
    light_curve_failure = find_light_curve_failure(run) if reached_light_curve else None
    return Diagnosis(run.passed, run.rate, failed, light_curve_failure)
