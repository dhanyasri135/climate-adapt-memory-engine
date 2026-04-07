import argparse
import json
from pathlib import Path

from stats_analysis import analyze_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Run statistical analysis on multipass dataset.")
    parser.add_argument(
        "--dataset",
        default="data_exports/megacity_multipass_dataset.csv",
        help="Input dataset CSV path",
    )
    parser.add_argument("--top-n", type=int, default=25, help="Top N chi-square rows")
    parser.add_argument("--output", default=None, help="Optional JSON output path")
    args = parser.parse_args()

    result = analyze_dataset(Path(args.dataset), top_n=args.top_n)
    print(json.dumps(result, indent=2))

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
