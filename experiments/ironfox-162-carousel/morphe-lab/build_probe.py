#!/usr/bin/env python3
"""Build the disabled-by-default Morphe linkage probe for isolated QA."""
from argparse import ArgumentParser
from os import pathsep
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


MANIFEST = """Manifest-Version: 1.0
Name: IronFox 162.0 Tab Hook Lab
Description: Emulator-only bytecode hook verification
Version: 0.1.0-dev.1
Author: ByXuXy88
License: GPL-3.0
Patcher-Version: 2.8.2

"""


def build(
    java: Path, kotlin: Path, engine: Path, android_jar: Path, d8_jar: Path, output: Path,
    renderer: Path | None, original: Path | None, abi: str | None,
) -> None:
    compiler_jars = sorted(kotlin.glob("*.jar"))
    if not (kotlin / "kotlin-compiler-embeddable-2.3.20.jar").is_file():
        raise ValueError("The compiler directory must contain Kotlin 2.3.20 and its dependencies.")
    compiler_cp = pathsep.join(str(jar) for jar in compiler_jars)
    classpath = pathsep.join((str(engine), compiler_cp))
    sources = [Path(__file__).with_name("TabLayoutHookProbe.kt")]
    if renderer is not None:
        if original is None or abi is None:
            raise ValueError("The renderer requires a verified original APK and ABI.")
        run([
            sys.executable, Path(__file__).with_name("audit_staged_renderer.py"),
            original, renderer, abi,
        ], check=True)
        sources.append(Path(__file__).with_name("CarouselRenderPilot.kt"))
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
        output.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(jvm_jar) as jar, ZipFile(output, "w", compression=ZIP_DEFLATED) as bundle:
            for entry in jar.infolist():
                if not entry.is_dir() and entry.filename != "META-INF/MANIFEST.MF":
                    bundle.writestr(entry.filename, jar.read(entry))
            bundle.writestr("META-INF/MANIFEST.MF", MANIFEST)
            bundle.write(work / "classes.dex", "classes.dex")
            if renderer is not None:
                bundle.write(renderer, "extensions/ironfox-carousel.mpe")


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
    args = parser.parse_args()
    build(
        args.java, args.kotlin, args.engine, args.android_jar, args.d8, args.output,
        args.renderer, args.original, args.abi,
    )
