#!/usr/bin/env python3
"""Transfer the tested IronFox 162.0 x86_64 QA delta to the matching ARM64 APK."""

import argparse
import copy
import hashlib
import shutil
import struct
from pathlib import Path
from zipfile import ZipFile


MANIFEST = "AndroidManifest.xml"
EXPECTED_INPUT_SHA256 = {
    "official x86_64": "adc098f1e71bb1dae1738c82327ca043d662b9cf5c4e273017c76b14e931f1c5",
    "official ARM64": "64957999631bd615c1562324529e6f33e3ab891109be613d13e8761e44720b95",
    "tested x86_64 QA APK": "8c19fe71b0bc8d6ebb611d5d703ee177cc19a09a8dd04f182abe39ee4310728b",
}


def version_code_offset(xml):
    kind, header_length, size = struct.unpack_from("<HHI", xml)
    if kind != 3 or header_length != 8 or size != len(xml):
        raise ValueError("Invalid binary Android manifest")
    resources = ()
    offset = header_length
    while offset < size:
        kind, header_length, length = struct.unpack_from("<HHI", xml, offset)
        if not 8 <= header_length <= length or offset + length > size:
            raise ValueError("Invalid binary Android manifest chunk")
        if kind == 0x0180:
            resources = tuple(
                item[0] for item in struct.iter_unpack(
                    "<I", xml[offset + header_length:offset + length]
                )
            )
        if kind == 0x0102:
            extension = offset + header_length
            start, stride, count = struct.unpack_from("<HHH", xml, extension + 8)
            if start < 20 or stride < 20 or extension + start + count * stride > offset + length:
                raise ValueError("Invalid binary Android manifest attributes")
            for index in range(count):
                attribute = extension + start + index * stride
                name = struct.unpack_from("<I", xml, attribute + 4)[0]
                value = struct.unpack_from("<HBB", xml, attribute + 12)
                if name < len(resources) and resources[name] == 0x0101021B:
                    if value != (8, 0, 0x10):
                        raise ValueError("Expected integer android:versionCode")
                    return attribute + 16
            break
        offset += length
    raise ValueError("Missing versionCode on the manifest root")


def replace_version(xml, offset, code):
    return xml[:offset] + struct.pack("<I", code) + xml[offset + 4:]


def port_manifest(source, target, donor):
    source_offset = version_code_offset(source)
    target_offset = version_code_offset(target)
    donor_offset = version_code_offset(donor)
    source_code = struct.unpack_from("<I", source, source_offset)[0]
    target_code = struct.unpack_from("<I", target, target_offset)[0]
    donor_code = struct.unpack_from("<I", donor, donor_offset)[0]
    if source_code != donor_code or replace_version(source, source_offset, target_code) != target:
        raise ValueError("Official manifests differ beyond the expected versionCode")
    return replace_version(donor, donor_offset, target_code)


def payload(apk):
    entries = {}
    seen = set()
    for entry in apk.infolist():
        name = entry.filename
        if name in seen:
            raise ValueError(f"Duplicate ZIP entry: {name}")
        seen.add(name)
        if entry.is_dir():
            continue
        prefix, _, suffix = name.upper().rpartition("/")
        if prefix == "META-INF" and (
            suffix == "MANIFEST.MF" or suffix.startswith("SIG-")
            or suffix.endswith((".SF", ".RSA", ".DSA", ".EC"))
        ):
            continue
        entries[name] = entry
    return entries


def digest_entry(apk, entry):
    with apk.open(entry) as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def port_delta(source, target, donor, output_path):
    original, arm64, tested = map(payload, (source, target, donor))
    changed = {}
    for name in sorted(original.keys() | tested.keys()):
        before = digest_entry(source, original[name]) if name in original else None
        after = digest_entry(donor, tested[name]) if name in tested else None
        if before == after:
            continue
        if name.startswith("lib/") or name.rsplit("/", 1)[-1] == "omni.ja":
            raise ValueError(f"The tested delta changes Gecko or native libraries: {name}")
        if name == MANIFEST:
            changed[name] = port_manifest(source.read(name), target.read(name), donor.read(name))
            continue
        current = digest_entry(target, arm64[name]) if name in arm64 else None
        if current != before:
            raise ValueError(f"Official ABI payloads conflict at {name}")
        changed[name] = None

    with output_path.open("xb") as stream, ZipFile(stream, "w") as output:
        for name in sorted(arm64.keys() | changed.keys()):
            if name in changed and name not in tested:
                continue
            apk, entry = (donor, tested[name]) if name in changed else (target, arm64[name])
            if name == MANIFEST and name in changed:
                output.writestr(copy.copy(entry), changed[name])
                continue
            with apk.open(entry) as data, output.open(copy.copy(entry), "w") as dest:
                shutil.copyfileobj(data, dest)
    return len(changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_x86", type=Path)
    parser.add_argument("official_arm64", type=Path)
    parser.add_argument("test_donor", type=Path)
    parser.add_argument("unsigned_output", type=Path)
    args = parser.parse_args()
    inputs = (args.official_x86, args.official_arm64, args.test_donor)
    for (name, expected), path in zip(EXPECTED_INPUT_SHA256.items(), inputs, strict=True):
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                parser.error(f"unexpected SHA-256 for {name}: {path}")
    with ZipFile(inputs[0]) as source, ZipFile(inputs[1]) as target, ZipFile(inputs[2]) as donor:
        count = port_delta(source, target, donor, args.unsigned_output)
    print(f"Transferred {count} verified entries. Output must be zipaligned before signing.")


if __name__ == "__main__":
    main()
