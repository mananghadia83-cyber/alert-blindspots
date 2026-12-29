import argparse
import json

from alert_blindspots.baseline import summarise_baseline
from alert_blindspots.pinned_filter import PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser(prog="alert-blindspots")
    parser.add_argument("command", choices=["baseline"])
    parser.parse_args()
    text = json.dumps(summarise_baseline(), indent=2) + "\n"
    (PROJECT_ROOT / "results" / "baseline.json").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
