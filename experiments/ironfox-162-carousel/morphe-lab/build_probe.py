#!/usr/bin/env python3
"""Build the disabled-by-default Morphe linkage probe for isolated QA."""
from argparse import ArgumentParser
from hashlib import file_digest
from os import pathsep
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


MANIFEST = """Manifest-Version: 1.0
Name: IronFox 162.0 Tab Hook Lab
Description: Emulator-only bytecode hook verification
Version: 0.1.0-dev.1
Author: ByXuXy88
License: GPL-3.0
Patcher-Version: 2.8.2

"""

LEGACY_DONOR_SHA256 = "8c19fe71b0bc8d6ebb611d5d703ee177cc19a09a8dd04f182abe39ee4310728b"
LEGACY_STOCK_SHA256 = "adc098f1e71bb1dae1738c82327ca043d662b9cf5c4e273017c76b14e931f1c5"
LEGACY_ICONS = (
    "abla", "adguard", "gmail", "hm", "iptvextreme", "peerflix",
    "proton", "quiron", "solred", "spliiit", "toyota", "windscribe",
)


def add_entry(output: ZipFile, name: str, data: bytes) -> None:
    entry = ZipInfo(name)
    entry.compress_type = ZIP_DEFLATED
    output.writestr(entry, data)


def add_legacy_art(output: ZipFile, donor_path: Path) -> None:
    with donor_path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != LEGACY_DONOR_SHA256:
            raise ValueError("Unexpected local donor for the private IronFox artwork")
        stream.seek(0)
        with ZipFile(stream) as donor:
            names = [f"morphe_private_shortcut_{name}" for name in LEGACY_ICONS]
            for name in (*names, "xuxy_windscribe_toolbar_logo"):
                path = f"res/drawable-nodpi/{name}.png"
                data = donor.read(path)
                if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError(f"Expected a PNG drawable: {path}")
                add_entry(output, f"legacy-ironfox/{path}", data)


def build(
    java: Path, kotlin: Path, engine: Path, android_jar: Path, d8_jar: Path, output: Path,
    renderer: Path | None, original: Path | None, abi: str | None,
    legacy_donor: Path | None = None, recovered_stock: Path | None = None,
) -> None:
    compiler_jars = sorted(kotlin.glob("*.jar"))
    inputs = (java, engine, android_jar, d8_jar, renderer, original, legacy_donor, recovered_stock)
    for path in (*inputs, *compiler_jars):
        if path is not None and (
            output.resolve() == path.resolve() or (output.exists() and path.exists() and output.samefile(path))
        ):
            raise ValueError(f"Bundle output refers to an input file: {path}")
    if not (kotlin / "kotlin-compiler-embeddable-2.3.20.jar").is_file():
        raise ValueError("The compiler directory must contain Kotlin 2.3.20 and its dependencies.")
    compiler_cp = pathsep.join(str(jar) for jar in compiler_jars)
    classpath = pathsep.join((str(engine), compiler_cp))
    sources = [Path(__file__).with_name("IronFoxLabTarget.kt")]
    if recovered_stock is None:
        sources.append(Path(__file__).with_name("TabLayoutHookProbe.kt"))
    if renderer is not None:
        if original is None or abi is None:
            raise ValueError("The renderer requires a verified original APK and ABI.")
        run([
            sys.executable, Path(__file__).with_name("audit_staged_renderer.py"),
            original, renderer, abi,
        ], check=True)
        sources.append(Path(__file__).with_name("CarouselRenderPilot.kt"))
    if (recovered_stock is None) != (legacy_donor is None):
        raise ValueError("The recovered pack requires both the pinned stock APK and the local donor APK")
    if recovered_stock is not None:
        if renderer is not None:
            raise ValueError("The recovered pack cannot include a second renderer")
        assert legacy_donor is not None
        for path, expected in ((recovered_stock, LEGACY_STOCK_SHA256), (legacy_donor, LEGACY_DONOR_SHA256)):
            with path.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Unexpected input for recovered IronFox pack: {path}")
        sources.extend(Path(__file__).with_name(name) for name in (
            "LegacyIronFoxResources.kt", "RecoveredIronFoxPack.kt",
        ))
    with TemporaryDirectory() as working:
        work = Path(working)
        jvm_jar = work / "probe.jar"
        run([
            java, "-Xmx1g", "-cp", compiler_cp, "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler",
            "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-Xcontext-parameters",
            "-classpath", classpath, "-d", jvm_jar, *sources,
        ], check=True)
        run([
            java, "-Xmx1g", "-cp", d8_jar, "com.android.tools.r8.D8", "--min-api", "26",
            "--lib", android_jar, "--classpath", engine, "--output", work, jvm_jar,
        ], check=True)
        if recovered_stock is not None:
            run([
                java, "-Xmx1g", "-cp", pathsep.join((str(jvm_jar), classpath)),
                "app.template.patches.ironfox.lab.PrepareRecoveredIronFoxPack",
                recovered_stock, legacy_donor, work,
            ], check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as staged:
            bundle_path = Path(staged) / "bundle.mpp"
            write_bundle(jvm_jar, work, bundle_path, renderer, legacy_donor, recovered_stock is not None)
            bundle_path.replace(output)


def write_bundle(
    jvm_jar: Path, work: Path, output: Path, renderer: Path | None,
    legacy_donor: Path | None, recovered: bool,
) -> None:
    with ZipFile(jvm_jar) as jar, ZipFile(output, "w", compression=ZIP_DEFLATED) as bundle:
        for entry in sorted(jar.infolist(), key=lambda entry: entry.filename):
            if not entry.is_dir() and entry.filename != "META-INF/MANIFEST.MF":
                add_entry(bundle, entry.filename, jar.read(entry))
        manifest = MANIFEST
        if recovered:
            manifest = manifest.replace("Tab Hook Lab", "Recovered Pack Lab").replace(
                "Emulator-only bytecode hook verification", "Pinned local IronFox recovery for QA"
            ).replace("0.1.0-dev.1", "0.1.0-dev.2")
        add_entry(bundle, "META-INF/MANIFEST.MF", manifest.encode())
        add_entry(bundle, "classes.dex", (work / "classes.dex").read_bytes())
        if renderer is not None:
            add_entry(bundle, "extensions/ironfox-carousel.mpe", renderer.read_bytes())
        if legacy_donor is not None:
            add_legacy_art(bundle, legacy_donor)
        if recovered:
            for name in ("stock-fingerprints.txt", "replacements.dex", "extensions.mpe"):
                add_entry(bundle, f"legacy-ironfox/{name}", (work / name).read_bytes())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--java", required=True, type=Path)
    parser.add_argument("--kotlin", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--android-jar", required=True, type=Path)
    parser.add_argument("--d8", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--renderer", type=Path)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--abi", choices=("arm64-v8a", "x86_64"))
    parser.add_argument("--legacy-resources-from", type=Path)
    parser.add_argument("--recovered-stock-x86", type=Path)
    args = parser.parse_args()
    build(
        args.java, args.kotlin, args.engine, args.android_jar, args.d8, args.output,
        args.renderer, args.original, args.abi, args.legacy_resources_from, args.recovered_stock_x86,
    )
