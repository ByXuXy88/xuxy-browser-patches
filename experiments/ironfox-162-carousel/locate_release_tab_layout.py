#!/usr/bin/env python3
"""Locate the stock tab layout entry point in a verified IronFox release APK."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from androguard.core.dex import DEX
from loguru import logger

from official_apk_check import RELEASE, inspect


TAB_LAYOUT = "Lorg/mozilla/fenix/tabstray/ui/tabpage/TabLayoutKt;"


def describe_entry(dex_bytes: bytes) -> dict:
    classes = [item for item in DEX(dex_bytes).get_classes() if item.get_name() == TAB_LAYOUT]
    if len(classes) != 1:
        raise ValueError(f"Expected one {TAB_LAYOUT}, found {len(classes)}.")
    methods = [method for method in classes[0].get_methods() if method.get_name() == "TabLayout-WoebZNQ"]
    if len(methods) != 1 or methods[0].get_code() is None:
        raise ValueError("Could not uniquely locate the tab layout implementation.")

    entry = methods[0]
    targets = {"TabGrid": [], "TabList-JGQXxLc": []}
    for offset, instruction in entry.get_instructions_idx():
        if not instruction.get_name().startswith("invoke-static"):
            continue
        reference = instruction.get_output()
        for target in targets:
            if f"{TAB_LAYOUT}->{target}(" in reference:
                targets[target].append(offset)
    if any(len(offsets) != 1 for offsets in targets.values()):
        raise ValueError(f"Expected one native branch per layout, found {targets}.")

    return {
        "class": TAB_LAYOUT,
        "method": entry.get_name(),
        "descriptor": entry.get_descriptor().replace(" ", ""),
        "branch_offsets_bytes": {target: offsets[0] for target, offsets in targets.items()},
        "instructions_sha256": sha256(entry.get_code().get_bc().get_raw()).hexdigest(),
    }


if __name__ == "__main__":
    logger.disable("androguard")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    options = parser.parse_args()
    inspect(options.apk, options.abi)
    with ZipFile(options.apk) as archive:
        result = describe_entry(archive.read("classes3.dex"))
    print(json.dumps(result, indent=2))
