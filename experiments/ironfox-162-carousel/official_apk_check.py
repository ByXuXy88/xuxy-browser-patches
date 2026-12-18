#!/usr/bin/env python3
"""Read-only input check for the original IronFox 162.0 release APK."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

RELEASE = {
    "arm64-v8a": "bbdc2f015bf92e9ea8ce78bc987253210be80b2cf32a906f9db9fcff1b3dfba4b80a783795f26280805cacbdc6689b820fdb5b9260087ce97a3e49dec58b057f",
    "x86_64": "c2d1eab5ecf5f5290cd853a6c13e70afac17858bdfa92d0506f026586d820cc0b63bebe69716e29355bf2bb2ce2ae773ded365fc9f46c3a720ec90d54aeec2ef",
}


def inspect(apk: Path, abi: str) -> dict:
    with apk.open("rb") as stream:
        checksum = file_digest(stream, "sha512").hexdigest()
    if checksum != RELEASE[abi]:
        raise ValueError(f"{apk.name}: SHA-512 does not match the official {abi} release.")
    with ZipFile(apk) as archive:
        files = archive.namelist()
        if not any(name.startswith(f"lib/{abi}/") and name.endswith(".so") for name in files):
            raise ValueError(f"{apk.name}: missing {abi} native libraries.")
        bytecode = {}
        for name in sorted(name for name in files if re.fullmatch(r"classes\d*\.dex", name)):
            data = archive.read(name)
            bytecode[name] = {
                "sha256": sha256(data).hexdigest(),
                "tabLayout": b"TabLayoutKt" in data,
                "privacyCard": b"TrackersBlockedCardKt" in data,
            }
    return {"abi": abi, "sha512": checksum, "dex": bytecode}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("abi", choices=RELEASE)
    args = parser.parse_args()
    print(json.dumps(inspect(args.apk, args.abi), indent=2))
