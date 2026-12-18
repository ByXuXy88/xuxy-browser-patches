#!/usr/bin/env python3
"""Check namespaced renderer classes and enumerate unresolved stock DEX references."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from androguard.core.dex import DEX
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from official_apk_check import RELEASE, inspect


NAMESPACE = "Lapp/template/extension/ironfoxlab/"
SHIMS = {
    NAMESPACE + name + ";"
    for name in (
        "PagerPageCount", "PagerTabKey", "StockTabCard", "DragStart", "DragCancel", "DragDelta",
        "TabLayoutBridge", "ShowNativeGrid", "StockPager",
    )
}
# Framework references are left to the Android verifier. They are not APK classes.
FRAMEWORK = ("Ljava/", "Ljavax/", "Landroid/", "Ldalvik/", "Lorg/xmlpull/")


def read_stock(apk: Path) -> tuple[dict, set, set]:
    types, methods, fields = {}, set(), set()
    with ZipFile(apk) as archive:
        for name in archive.namelist():
            if not re.fullmatch(r"classes\d*\.dex", name):
                continue
            dex = DEX(archive.read(name))
            types.update((cls.get_name(), cls.get_access_flags()) for cls in dex.get_classes())
            for item in dex.get_methods():
                methods.add((item.get_class_name(), item.get_name(), item.get_descriptor().replace(" ", "")))
            for item in dex.get_fields():
                fields.add((item.get_class_name(), item.get_name(), item.get_descriptor()))
    return types, methods, fields


def inspect_renderer(data: bytes, stock: tuple[set, set, set]) -> dict:
    stock_types, stock_methods, stock_fields = stock
    dex = DEX(data)
    classes = list(dex.get_classes())
    staged = {cls.get_name() for cls in classes}
    if (len(staged - SHIMS) != 15 or not SHIMS <= staged
            or not all(cls.startswith(NAMESPACE) for cls in staged) or staged.intersection(stock_types)):
        raise ValueError(f"Unexpected staged renderer classes or collision: {sorted(staged)}")
    methods = {
        (cls.get_name(), m.get_name(), m.get_descriptor().replace(" ", ""))
        for cls in classes for m in cls.get_methods()
    }
    fields = {
        (cls.get_name(), f.get_name(), f.get_descriptor())
        for cls in classes for f in cls.get_fields()
    }
    # Use the staging DEX tables so the audit covers indirect callbacks and field/type operands too.
    known_types = set(stock_types) | staged
    incompatible_interfaces = {
        interface
        for cls in classes for interface in cls.get_interfaces()
        if interface in stock_types and not (stock_types[interface] & 0x0200)
    }
    missing_types = {
        type_desc for index in range(dex.get_header_item().type_ids_size)
        if (type_desc := dex.get_cm_type(index).lstrip("[")).startswith("L")
        and not type_desc.startswith(FRAMEWORK)
        and type_desc not in known_types
    }
    unresolved_methods = []
    for item in dex.get_methods():
        owner, name = item.get_class_name(), item.get_name()
        descriptor = item.get_descriptor().replace(" ", "")
        if not owner.lstrip("[").startswith(FRAMEWORK) and (owner, name, descriptor) not in (
            stock_methods if owner not in staged else methods
        ):
            unresolved_methods.append(f"{owner}->{name}{descriptor}")
    unresolved_fields = []
    for item in dex.get_fields():
        owner, name, descriptor = item.get_class_name(), item.get_name(), item.get_descriptor()
        if not owner.startswith(FRAMEWORK) and (owner, name, descriptor) not in (
            stock_fields if owner not in staged else fields
        ):
            unresolved_fields.append(f"{owner}->{name}:{descriptor}")
    return {
        "namespaced_classes": sorted(staged),
        "missing_types": sorted(missing_types),
        "non_interface_implementations": sorted(incompatible_interfaces),
        "unmatched_method_references": sorted(set(unresolved_methods)),
        "unmatched_field_references": sorted(set(unresolved_fields)),
    }


if __name__ == "__main__":
    logger.disable("androguard")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("staging_dex", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    args = parser.parse_args()
    inspect(args.original, args.abi)
    report = inspect_renderer(args.staging_dex.read_bytes(), read_stock(args.original))
    print(json.dumps(report, indent=2))
    raise SystemExit(2 if any(report[key] for key in (
        "missing_types", "non_interface_implementations",
        "unmatched_method_references", "unmatched_field_references"
    )) else 0)
