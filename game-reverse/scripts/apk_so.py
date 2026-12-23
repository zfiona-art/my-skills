"""Read one Android native library from an APK and pass it to Linux REA."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


# ELF class and e_machine, per Android ABI.
ABIS = {"arm64-v8a": (2, 183), "armeabi-v7a": (1, 40),
        "x86_64": (2, 62), "x86": (1, 3), "riscv64": (2, 243)}


def extract(apk, member, output):
    match = re.fullmatch(r"lib/([^/]+)/([^/\\:]+\.so)", member)
    if not match or match[1] not in ABIS:
        raise ValueError("Select one lib/<ABI>/<name>.so entry")
    with zipfile.ZipFile(apk) as archive:
        entries = [item for item in archive.infolist() if item.filename == member]
        if len(entries) != 1:
            raise ValueError(f"Expected one {member}, found {len(entries)}")
        if entries[0].file_size > shutil.disk_usage(output.parent).free:
            raise ValueError("Not enough space to extract library")
        with archive.open(entries[0]) as src:
            header = src.read(20)
            if (len(header) != 20 or header[:4] != b"\x7fELF" or header[5] != 1
                    or int.from_bytes(header[16:18], "little") != 3
                    or (header[4], int.from_bytes(header[18:20], "little")) != ABIS[match[1]]):
                raise ValueError("Not an Android ELF shared object matching the requested ABI")
            digest = hashlib.sha256(header)
            with output.open("xb") as dst:
                dst.write(header)
                while chunk := src.read(1024 * 1024):
                    digest.update(chunk)
                    dst.write(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("member", help="Exact APK member, e.g. lib/arm64-v8a/libexample.so")
    parser.add_argument("--procedure", help="Optional named function for decompilation")
    parser.add_argument("--distro", default="REA")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="rea-apk-") as tmp:
        library = Path(tmp).resolve() / "module.so"
        checksum = extract(args.apk, args.member, library)
        print(json.dumps({"member": args.member, "sha256": checksum}), file=sys.stderr)
        prefix = []
        path = str(library)
        if sys.platform == "win32":
            # Stream to a private Linux directory, independent of Windows mount settings.
            prefix = ["wsl.exe", "-d", args.distro, "--cd", "/", "--exec",
                      "/bin/bash", "-c", """
set -eu
work=$(mktemp -d)
trap 'rm -f "$work/module.so"; rmdir "$work"' EXIT
cat > "$work/module.so"
cd "$work"
"$@" </dev/null
""", "apk-so"]
            path = "./module.so"
        action = ["decompile", path, "--procedure", args.procedure] if args.procedure else ["analyze", path]
        with library.open("rb") as stream:
            return subprocess.run(prefix + ["/usr/local/bin/rea", *action,
                                            "--provider", "ghidra", "--json"],
                                  stdin=stream if prefix else subprocess.DEVNULL).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
