from collections import Counter

from alert_blindspots.diagnosis import BASIC_CUTS, diagnose
from alert_blindspots.fink_test_data import load_regular_test_alerts
from alert_blindspots.pinned_filter import PINNED_COMMIT, ForbiddenSdss, run_filter_on_batch


def count_survivors_in_order(diagnoses):
    remaining = list(diagnoses)
    survivors = {}
    for reason in BASIC_CUTS:
        remaining = [item for item in remaining if reason not in item.failed_basic_cuts]
        survivors[reason] = len(remaining)
    return survivors


def summarise_baseline():
    alerts = load_regular_test_alerts()
    batch = run_filter_on_batch(alerts, ForbiddenSdss())
    diagnoses = [diagnose(alert, ForbiddenSdss()) for _, alert in alerts.iterrows()]
    if [item.passed for item in diagnoses] != batch["passed"].tolist():
        raise RuntimeError("Running alerts one by one changed the filter's decisions")
    failure_counts = Counter(reason for item in diagnoses for reason in item.reasons)
    only_reason = Counter(item.reasons[0] for item in diagnoses if len(item.reasons) == 1)
    reached = [
        {
            "origin": str(alert["origin"]),
            "objectId": alert["objectId"],
            "candid": int(alert["candid"]),
            "failed_because": item.light_curve_failure,
        }
        for (_, alert), item in zip(alerts.iterrows(), diagnoses)
        if not item.failed_basic_cuts
    ]
    return {
        "fink_filters_commit": PINNED_COMMIT,
        "data": "datatest/regular",
        "origin_counts": {str(k): v for k, v in Counter(alerts["origin"]).items()},
        "alerts": len(alerts),
        "objects": int(alerts["objectId"].nunique()),
        "passed": int(batch["passed"].sum()),
        "alerts_failing_each_condition": dict(failure_counts.most_common()),
        "alerts_failing_only_this_condition": dict(only_reason.most_common()),
        "alerts_left_after_each_basic_cut_in_order": count_survivors_in_order(diagnoses),
        "alerts_reaching_the_light_curve_check": reached,
    }
