#!/usr/bin/env python3
"""Verify that a local IronFox patch candidate preserves the original Gecko payload."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile

from official_apk_check import RELEASE, inspect


def engine_payload(apk: Path) -> dict[str, str]:
    with ZipFile(apk) as archive:
        entries = [
            item for item in archive.infolist()
            if not item.is_dir()
            and (item.filename.startswith("lib/") or item.filename.endswith("/omni.ja")
                 or item.filename == "omni.ja")
        ]
        if len({item.filename for item in entries}) != len(entries):
            raise ValueError(f"{apk.name}: duplicate engine entries.")
        if not any(item.filename.rsplit("/", 1)[-1] == "libxul.so" for item in entries):
            raise ValueError(f"{apk.name}: no libxul.so found.")
        if not any(item.filename.rsplit("/", 1)[-1] == "omni.ja" for item in entries):
            raise ValueError(f"{apk.name}: no omni.ja found.")
        hashes = {}
        for item in entries:
            with archive.open(item) as stream:
                hashes[item.filename] = file_digest(stream, "sha256").hexdigest()
        return hashes


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    args = parser.parse_args()
    inspect(args.original, args.abi)
    original = engine_payload(args.original)
    candidate = engine_payload(args.candidate)
    differences = [
        name for name in sorted(original.keys() | candidate.keys())
        if original.get(name) != candidate.get(name)
    ]
    print(json.dumps({"engine_entries": len(original), "differences": differences}, indent=2))
    raise SystemExit(bool(differences))
