#!/usr/bin/env python3
"""Verify that the lab hook adds only its expected markers to the tab entry."""
from argparse import ArgumentParser
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from androguard.core.dex import DEX
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_gecko_payload import engine_payload
from locate_release_tab_layout import TAB_LAYOUT
from official_apk_check import RELEASE, inspect


def tab_instructions(apk: Path) -> list:
    with ZipFile(apk) as archive:
        for name in archive.namelist():
            if not re.fullmatch(r"classes\d*\.dex", name):
                continue
            data = archive.read(name)
            if TAB_LAYOUT.encode() not in data:
                continue
            cls = next((cls for cls in DEX(data).get_classes() if cls.get_name() == TAB_LAYOUT), None)
            if cls is None:
                continue
            method, = (method for method in cls.get_methods() if method.get_name() == "TabLayout-WoebZNQ")
            return list(method.get_instructions())
    raise ValueError(f"{apk.name}: tab layout not found.")


def verify(original: Path, candidate: Path, abi: str) -> None:
    inspect(original, abi)
    if engine_payload(original) != engine_payload(candidate):
        raise ValueError("The patched APK changed the Gecko payload.")
    before = tab_instructions(original)
    after = tab_instructions(candidate)
    for branch in ("TabGrid", "TabList-JGQXxLc"):
        expected, = [ins for ins in before if f"{TAB_LAYOUT}->{branch}(" in ins.get_output()]
        actual, = [ins for ins in after if f"{TAB_LAYOUT}->{branch}(" in ins.get_output()]
        if (expected.get_name(), expected.get_output()) != (actual.get_name(), actual.get_output()):
            raise ValueError(f"The native {branch} call changed.")
        if branch == "TabGrid":
            index = after.index(actual)
            if [ins.get_name() for ins in after[index - 1:index + 2]] != [
                "nop", "invoke-static/range", "nop"
            ]:
                raise ValueError("The lab markers are missing.")
            del after[index + 1]
            del after[index - 1]
    if [ins.get_name() for ins in before] != [ins.get_name() for ins in after]:
        raise ValueError("The tab layout opcode sequence changed beyond the lab markers.")


if __name__ == "__main__":
    logger.disable("androguard")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    args = parser.parse_args()
    verify(args.original, args.candidate, args.abi)
    print(f"{args.abi}: native tab calls, lab markers and original Gecko payload verified.")
