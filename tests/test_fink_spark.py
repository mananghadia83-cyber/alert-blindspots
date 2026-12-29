import doctest
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from alert_blindspots.fink_test_data import HISTORY_FIELDS, load_regular_test_alerts
from alert_blindspots.pinned_filter import FINK_CHECKOUT, FILTER_MODULE, load_filter_module



def installed_java_version():
    java_home = os.environ.get("JAVA_HOME")
    java = str(Path(java_home) / "bin" / "java") if java_home else "java"
    try:
        output = subprocess.run([java, "-version"], capture_output=True, text=True).stderr
    except FileNotFoundError:
        return None
    version = re.search(r'version "(\d+)', output)
    return int(version.group(1)) if version else None


pytestmark = [
    pytest.mark.spark,
    pytest.mark.skipif(
        installed_java_version() != 17,
        reason=f"Spark 3.5 needs Java 17, found {installed_java_version()}",
    ),
]


@pytest.fixture(scope="module")
def spark():
    from pyspark.sql import SparkSession

    load_filter_module()
    patch = pytest.MonkeyPatch()
    patch.setenv("PYTHONPATH", str(FINK_CHECKOUT), prepend=os.pathsep)
    patch.setenv("PYSPARK_PYTHON", sys.executable)
    patch.chdir(FINK_CHECKOUT)
    session = (
        SparkSession.builder.master("local[2]")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    yield session
    session.stop()
    patch.undo()


def test_finks_own_doctest_passes(spark):
    module = load_filter_module()
    outcome = doctest.testmod(module, globs={**vars(module), "spark": spark})
    assert outcome.attempted > 0
    assert outcome.failed == 0
    assert module.__name__ == FILTER_MODULE


def test_our_history_arrays_match_finks_spark_helper(spark):
    from fink_utils.spark.utils import concat_col

    frame = spark.read.format("parquet").load("datatest/regular")
    for field in HISTORY_FIELDS:
        frame = concat_col(frame, field, prefix="c")
    rows = frame.select("candid", *[f"c{field}" for field in HISTORY_FIELDS]).collect()
    from_spark = {row["candid"]: row for row in rows}
    alerts = load_regular_test_alerts()
    assert set(from_spark) == set(alerts["candid"])
    for alert in alerts.to_dict("records"):
        for field in HISTORY_FIELDS:
            expected = from_spark[alert["candid"]][f"c{field}"]
            if field == "isdiffpos":
                assert list(alert["cisdiffposc"]) == expected
            else:
                np.testing.assert_array_equal(
                    alert[f"c{field}c"], np.array(expected, dtype=float)
                )
