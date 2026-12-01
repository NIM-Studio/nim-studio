"""Synchronize and validate packaged legal resources."""

import argparse
from pathlib import Path
from shutil import copy2

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "nim_studio" / "legal"

DOCUMENTS = {
    "LICENSE": "LICENSE.txt",
    "CITATION.cff": "CITATION.cff",
    "legal/RIGHTS.md": "RIGHTS.md",
    "legal/BETA_POLICY.md": "BETA_POLICY.md",
    "legal/THIRD_PARTY_LICENSES.md": "THIRD_PARTY_LICENSES.md",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check legal resources without modifying files.",
    )
    args = parser.parse_args()

    errors = []

    for source, destination in DOCUMENTS.items():
        src = ROOT / source
        dst = TARGET / destination

        if not src.is_file():
            errors.append(f"Missing canonical document: {source}")
            continue

        if args.check:
            if not dst.is_file():
                errors.append(f"Missing packaged document: {destination}")
            elif src.read_bytes() != dst.read_bytes():
                errors.append(f"Document mismatch: {destination}")
            else:
                print(f"Verified: {destination}")
        else:
            TARGET.mkdir(parents=True, exist_ok=True)
            copy2(src, dst)
            print(f"Synchronized: {source} -> {destination}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print("Legal document validation successful.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
