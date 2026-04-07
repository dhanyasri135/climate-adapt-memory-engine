import argparse
from pathlib import Path

from dataset_builder import build_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Build multipass-coded dataset from Chroma chunks.")
    parser.add_argument("--db-dir", default="vectorstore", help="Path to Chroma persist directory")
    parser.add_argument(
        "--output",
        default="data_exports/megacity_multipass_dataset.csv",
        help="Output CSV path",
    )
    parser.add_argument("--collection", default=None, help="Optional explicit collection name")
    parser.add_argument("--limit", type=int, default=None, help="Optional row limit for quick tests")
    args = parser.parse_args()

    result = build_dataset(
        db_dir=Path(args.db_dir),
        output_csv=Path(args.output),
        collection_name=args.collection,
        limit=args.limit,
    )
    print("Dataset build completed")
    print(result)


if __name__ == "__main__":
    main()
