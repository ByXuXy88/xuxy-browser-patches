"""Compare direct Compose calls in the lab class with exact method references in an APK."""
from argparse import ArgumentParser
from pathlib import Path
import re
import struct
import subprocess
from zipfile import ZipFile


def methods(data):
    def uint(offset):
        return struct.unpack_from("<I", data, offset)[0]

    def indexed(count_offset):
        return range(uint(count_offset)), uint(count_offset + 4)

    def string(offset):
        while data[offset] & 128:
            offset += 1
        start = offset + 1
        return data[start:data.index(0, start)].decode("utf-8", errors="replace")

    indices, offset = indexed(0x38)
    strings = [string(uint(offset + 4 * index)) for index in indices]
    indices, offset = indexed(0x40)
    types = [strings[uint(offset + 4 * index)] for index in indices]
    signatures = []
    indices, offset = indexed(0x48)
    for index in indices:
        _, returned, params = struct.unpack_from("<III", data, offset + 12 * index)
        parameter_types = [] if params == 0 else [
            types[struct.unpack_from("<H", data, params + 4 + 2 * slot)[0]]
            for slot in range(uint(params))
        ]
        signatures.append("(" + "".join(parameter_types) + ")" + types[returned])
    indices, offset = indexed(0x58)
    for index in indices:
        owner, signature, name = struct.unpack_from("<HHI", data, offset + 8 * index)
        yield types[owner], strings[name], signatures[signature]


def main(args):
    entries = set()
    with ZipFile(args.apk) as archive:
        for name in archive.namelist():
            if re.fullmatch(r"classes\d*\.dex", name):
                entries.update(methods(archive.read(name)))
    output = subprocess.run(
        [args.javap, "-c", "-p", args.reference_class],
        check=True, capture_output=True, text=True,
    ).stdout
    pattern = r"invokestatic\s+#[0-9]+\s+// (?:InterfaceMethod|Method) (androidx/compose/[^.]+)\.([^:]+):(\S+)"
    required = {("L" + owner + ";", name.strip('"'), signature)
                for owner, name, signature in re.findall(pattern, output)}
    for owner, name, signature in sorted(required - entries):
        print(f"MISSING {owner}->{name}{signature}")
    print(f"{len(required & entries)}/{len(required)} exact Compose static references found in DEX tables")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("reference_class", type=Path)
    parser.add_argument("javap", type=Path)
    main(parser.parse_args())
