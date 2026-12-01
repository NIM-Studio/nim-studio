"""Collect installed distribution licence metadata and notices."""

import json
import re
from importlib.metadata import distributions
from pathlib import Path
from shutil import copy2

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build-provenance" / "licenses"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = []

    for dist in distributions():
        name = dist.metadata.get("Name") or "unknown"
        version = dist.version

        safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", name)
        safe_version = re.sub(r"[^A-Za-z0-9_.-]", "_", version)
        folder = OUTPUT / f"{safe_name}-{safe_version}"

        record = {
            "name": name,
            "version": version,
            "license_expression": dist.metadata.get(
                "License-Expression"
            ),
            "license": dist.metadata.get("License"),
            "license_classifiers": [
                item
                for item in dist.metadata.get_all("Classifier", [])
                if item.startswith("License ::")
            ],
            "declared_license_files": dist.metadata.get_all(
                "License-File", []
            ),
            "collected_files": [],
        }

        for entry in dist.files or []:
            parts = entry.parts

            if ".." in parts or entry.is_absolute():
                continue

            filename = entry.name.upper()

            is_notice = (
                filename.startswith(
                    (
                        "LICENSE",
                        "LICENCE",
                        "COPYING",
                        "NOTICE",
                        "COPYRIGHT",
                    )
                )
                or any(
                    part.lower() == "licenses"
                    for part in parts
                )
            )

            if not is_notice:
                continue

            source = Path(dist.locate_file(entry))

            if not source.is_file():
                continue

            destination = folder.joinpath(*parts)
            destination.parent.mkdir(
                parents=True, exist_ok=True
            )

            copy2(source, destination)

            record["collected_files"].append(
                destination.relative_to(OUTPUT).as_posix()
            )

        records.append(record)

    records.sort(key=lambda item: item["name"].lower())

    (OUTPUT / "license-inventory.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Recorded {len(records)} installed distributions.")
    print(f"Licence inventory: {OUTPUT}")


if __name__ == "__main__":
    main()
