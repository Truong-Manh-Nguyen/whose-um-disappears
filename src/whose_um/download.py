"""Download EdAcc at the pinned revision. Usage: python -m whose_um.download data/edacc"""

from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import snapshot_download

from .data import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    dataset = load_config("data.yaml")["dataset"]
    print(snapshot_download(dataset["repo_id"], repo_type="dataset", revision=dataset["revision"], local_dir=args.root))


if __name__ == "__main__":
    main()
