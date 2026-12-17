#!/usr/bin/env python3
"""Find tentative R8 type correspondences and audit compiled carousel calls."""
from argparse import ArgumentParser
from collections import defaultdict
from difflib import SequenceMatcher
from hashlib import file_digest
import json
from pathlib import Path
import re
from zipfile import ZipFile

from androguard.core.dex import DEX
from loguru import logger

from audit_compose_abi import methods
from official_apk_check import RELEASE, inspect


TAB_PAGE = "Lorg/mozilla/fenix/tabstray/ui/tabpage/"
CAROUSEL = TAB_PAGE + "TabCarouselKt;"
ANCHORS = {
    TAB_PAGE + "TabLayoutKt;": ("TabLayout-WoebZNQ", "TabGrid", "TabList-JGQXxLc"),
    "Lorg/mozilla/fenix/trackingprotection/TrackersBlockedCardKt;": ("TrackersBlockedCard",),
}
SHORT_TYPE = re.compile(r"L[a-z][a-z0-9]{1,5}(?:\$[A-Za-z0-9]+)*;")
DESCRIPTOR = re.compile(r"L[^;]+;|[\[()ZBCSIFJDV]")
CALL = re.compile(r"(L[^;]+;)->([^ (]+)(\([^)]*\)\S+)$")
QA_HASH = "13657ce9251fb20d3c37982de21fb36072189e6d6c6804c20eb00fcf88c2cf42"
PAGER = ("Lrtc;", "a")
PAGER_STATE = ("Luuc;", "b")
COMPOSER_ENTRY = ("Ltf3;", "i", "(I)Lij7;")


def build_index(apk: Path) -> set[tuple[str, str, str]]:
    entries = set()
    with ZipFile(apk) as archive:
        for name in archive.namelist():
            if re.fullmatch(r"classes\d*\.dex", name):
                entries.update(methods(archive.read(name)))
    return entries


def anchor_aliases(stock: set, lab: set) -> tuple[dict, list[str]]:
    evidence = defaultdict(lambda: defaultdict(set))
    for owner, names in ANCHORS.items():
        for name in names:
            left = [sig for cls, method, sig in lab if (cls, method) == (owner, name)]
            right = [sig for cls, method, sig in stock if (cls, method) == (owner, name)]
            if len(left) != 1 or len(right) != 1:
                continue
            lab_types = DESCRIPTOR.findall(left[0])
            stock_types = DESCRIPTOR.findall(right[0])
            if len(lab_types) != len(stock_types):
                continue
            if any(
                old != new and not (SHORT_TYPE.fullmatch(old) and SHORT_TYPE.fullmatch(new))
                for old, new in zip(lab_types, stock_types, strict=True)
            ):
                continue
            for old, new in zip(lab_types, stock_types, strict=True):
                if SHORT_TYPE.fullmatch(old) and SHORT_TYPE.fullmatch(new):
                    evidence[old][new].add(name)

    reverse = defaultdict(set)
    for old, candidates in evidence.items():
        for new in candidates:
            reverse[new].add(old)
    aliases = {}
    ambiguous = []
    for old, candidates in sorted(evidence.items()):
        if len(candidates) != 1:
            ambiguous.append(old)
            continue
        new, names = next(iter(candidates.items()))
        if len(reverse[new]) != 1:
            ambiguous.append(old)
            continue
        if len(names) >= 2:
            aliases[old] = {"stock": new, "anchors": sorted(names)}
    return aliases, ambiguous


def carousel_calls(apk: Path) -> set[tuple[str, str, str]]:
    calls = set()
    with ZipFile(apk) as archive:
        dex = DEX(archive.read("classes3.dex"))
        cls, = [item for item in dex.get_classes() if item.get_name() == CAROUSEL]
        for method in cls.get_methods():
            for instruction in method.get_instructions():
                if not instruction.get_name().startswith("invoke"):
                    continue
                match = CALL.search(instruction.get_output().replace(" ", ""))
                if match is not None and match[1] != CAROUSEL:
                    calls.add(match.groups())
    return calls


def describe_call(call: tuple[str, str, str]) -> str:
    return f"{call[0]}->{call[1]}{call[2]}"


def remap_call(call: tuple[str, str, str], aliases: dict) -> tuple[str, str, str]:
    def replace(token: re.Match) -> str:
        return aliases.get(token[0], {}).get("stock", token[0])

    return SHORT_TYPE.sub(replace, call[0]), call[1], SHORT_TYPE.sub(replace, call[2])


def describe_shape(descriptor: str, aliases: dict[str, str], known: set[str]) -> str:
    def replace(token: re.Match) -> str:
        mapped = aliases.get(token[0], token[0])
        return mapped if mapped in known else "L?;"

    return SHORT_TYPE.sub(replace, descriptor)


def method_opcodes(apk: Path, call: tuple[str, str, str]) -> list[str]:
    owner, name, descriptor = call
    with ZipFile(apk) as archive:
        for item in archive.namelist():
            if not re.fullmatch(r"classes\d*\.dex", item):
                continue
            data = archive.read(item)
            if call not in methods(data):
                continue
            for cls in DEX(data).get_classes():
                if cls.get_name() != owner:
                    continue
                for method in cls.get_methods():
                    if method.get_name() == name and method.get_descriptor().replace(" ", "") == descriptor:
                        return [
                            instruction.get_name().removesuffix("/range").removesuffix("/from16")
                            for instruction in method.get_instructions()
                        ]
    raise ValueError(f"{apk.name}: definition of {describe_call(call)} not found.")


def compare_opcodes(original: Path, lab_qa: Path, candidate: tuple, lab_call: tuple) -> float:
    lab_opcodes = method_opcodes(lab_qa, lab_call)
    stock_opcodes = method_opcodes(original, candidate)
    similarity = SequenceMatcher(None, lab_opcodes, stock_opcodes, autojunk=False).ratio()
    if similarity < 0.9:
        raise ValueError(f"Unconfirmed release method: {describe_call(candidate)}.")
    return round(similarity, 4)


def compare_pager(original: Path, lab_qa: Path, stock: set, calls: set, aliases: dict) -> dict:
    lab_matches = [call for call in calls if call[:2] == PAGER]
    if len(lab_matches) != 1:
        raise ValueError("Expected one pager call from the pinned carousel.")
    lab_call = lab_matches[0]
    known_stock = set(aliases.values())
    shape = describe_shape(lab_call[2], aliases, known_stock)
    candidates = [
        entry for entry in stock if entry[:2] == PAGER
        and describe_shape(entry[2], {}, known_stock) == shape
    ]
    if len(candidates) != 1:
        raise ValueError("Expected one release pager candidate at the corroborated symbol.")
    candidate = candidates[0]
    similarity = compare_opcodes(original, lab_qa, candidate, lab_call)
    pager_aliases = {}
    for old, new in zip(DESCRIPTOR.findall(lab_call[2]), DESCRIPTOR.findall(candidate[2]), strict=True):
        if not (SHORT_TYPE.fullmatch(old) and SHORT_TYPE.fullmatch(new)) or old in aliases:
            continue
        if pager_aliases.get(old, new) != new or (
            old not in pager_aliases and new in (*aliases.values(), *pager_aliases.values())
        ):
            raise ValueError(f"Ambiguous pager type correspondence for {old}.")
        pager_aliases[old] = new
    return {
        "lab": describe_call(lab_call),
        "stock_candidate": describe_call(candidate),
        "opcode_similarity": similarity,
        "additional_tentative_aliases": pager_aliases,
    }


def map_composer(stock: set, calls: set, aliases: dict) -> dict[str, str]:
    if COMPOSER_ENTRY not in calls:
        raise ValueError("Expected the pinned Compose entry call.")
    lab_owner, entry_name, lab_signature = COMPOSER_ENTRY
    lab_composer = lab_signature.split(")")[1]
    stock_owner = aliases[lab_owner]["stock"]
    entry, = [
        call for call in stock
        if call[:2] == (stock_owner, entry_name) and re.fullmatch(r"\(I\)L[a-z][a-z0-9]+;", call[2])
    ]
    stock_composer = entry[2].split(")")[1]
    composer_calls = [call for call in calls if call[0] == lab_composer]
    confirmed = sum(
        (stock_composer, *remap_call(call, aliases)[1:]) in stock
        for call in composer_calls
    )
    if not composer_calls or confirmed * 4 < len(composer_calls) * 3:
        raise ValueError("The release Compose receiver does not match the pinned call sites.")
    return {lab_composer: stock_composer}


if __name__ == "__main__":
    logger.disable("androguard")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("lab_qa", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    options = parser.parse_args()
    inspect(options.original, options.abi)
    with options.lab_qa.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != QA_HASH:
            raise SystemExit("Expected the pinned, optimized carousel laboratory APK.")
    stock, lab = build_index(options.original), build_index(options.lab_qa)
    aliases, ambiguous = anchor_aliases(stock, lab)
    direct = set()
    remapped = {}
    unresolved = set()
    calls = carousel_calls(options.lab_qa)
    substitutions = {lab_type: item["stock"] for lab_type, item in aliases.items()}
    pager = compare_pager(options.original, options.lab_qa, stock, calls, substitutions)
    for lab_type, stock_type in pager["additional_tentative_aliases"].items():
        aliases[lab_type] = {"stock": stock_type, "anchors": ["optimized horizontal pager"]}
        substitutions[lab_type] = stock_type
    lab_state, = [call for call in calls if call[:2] == PAGER_STATE]
    state_signature = remap_call(lab_state, aliases)[2]
    stock_state, = [call for call in stock if call[1:] == (PAGER_STATE[1], state_signature)]
    state_similarity = compare_opcodes(options.original, options.lab_qa, stock_state, lab_state)
    state_owner = stock_state[0]
    aliases[PAGER_STATE[0]] = {"stock": state_owner, "anchors": ["optimized pager state"]}
    substitutions[PAGER_STATE[0]] = state_owner
    for lab_type, stock_type in map_composer(stock, calls, aliases).items():
        aliases[lab_type] = {"stock": stock_type, "anchors": ["Compose group entry and receiver methods"]}
        substitutions[lab_type] = stock_type
    known_stock = set(substitutions.values())
    shape_counts = defaultdict(int)
    for _, _, descriptor in stock:
        shape_counts[describe_shape(descriptor, {}, known_stock)] += 1
    for call in calls:
        mapped = remap_call(call, aliases)
        if call == mapped and call in stock:
            direct.add(describe_call(call))
        elif call != mapped and mapped in stock:
            remapped[describe_call(call)] = describe_call(mapped)
        else:
            shape = describe_shape(call[2], substitutions, known_stock)
            unresolved.add((describe_call(call), shape_counts[shape]))
    if not (direct or remapped or unresolved):
        raise SystemExit("No carousel call instructions found.")
    print(json.dumps({
        "pager_candidate": pager,
        "pager_state_candidate": {
            "lab": describe_call(lab_state),
            "stock_candidate": describe_call(stock_state),
            "opcode_similarity": state_similarity,
        },
        "tentative_type_aliases": aliases,
        "ambiguous_lab_types": ambiguous,
        "exact_stock_method_references": sorted(direct),
        "method_references_after_tentative_remap": dict(sorted(remapped.items())),
        "unresolved": [
            {"reference": reference, "stock_descriptor_shape_count": count}
            for reference, count in sorted(unresolved)
        ],
    }, indent=2))
