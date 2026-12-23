"""Prepare isolated Python image dependencies; external design/Unity access is checked by the agent."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

PACKAGES = {"Pillow": "PIL", "psd-tools": "psd_tools"}
PROBE = r'''
import importlib, importlib.metadata, json, sys
result = {}
for distribution, module in json.loads(sys.argv[1]).items():
    try:
        importlib.import_module(module)
        result[distribution] = {"available": True, "version": importlib.metadata.version(distribution)}
    except Exception as error:
        result[distribution] = {"available": False, "error": type(error).__name__ + ": " + str(error)}
print(json.dumps(result))
'''


def probe(python, required):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(
        [str(python), "-c", PROBE, json.dumps(required)],
        capture_output=True, text=True, timeout=60, env=env,
    )
    if result.returncode:
        raise RuntimeError("Python dependency probe failed: " + result.stderr.strip())
    return json.loads(result.stdout)


def ready(status):
    return all(item["available"] for item in status.values())


def run(command, timeout):
    # Keep stdout exclusively machine-readable JSON; package logs go to stderr.
    subprocess.run([str(part) for part in command], check=True, stdout=sys.stderr,
                   stderr=sys.stderr, timeout=timeout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("psd", "lanhu", "figma", "image"), required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Report only; never create/install an environment.")
    args = parser.parse_args()
    required = {"Pillow": PACKAGES["Pillow"]}
    if args.source == "psd":
        required["psd-tools"] = PACKAGES["psd-tools"]
    work = args.work_dir.expanduser().resolve()
    environment = work / ".venv-ui-assets"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    candidates = [python, Path(sys.executable)] if python.is_file() else [Path(sys.executable)]
    selected = None
    status = None
    for candidate in candidates:
        try:
            current = probe(candidate, required)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            if candidate == Path(sys.executable):
                raise
            continue
        if selected is None or ready(current):
            selected, status = candidate, current
        if ready(current):
            break
    installed = False
    if not ready(status) and not args.check:
        work.mkdir(parents=True, exist_ok=True)
        if not (environment / "pyvenv.cfg").is_file():
            if environment.exists():
                raise RuntimeError("Refusing to overwrite a non-venv path: " + str(environment))
            run([sys.executable, "-m", "venv", environment], 180)
        selected = python
        status = probe(selected, required)
        missing = [name for name, value in status.items() if not value["available"]]
        if missing:
            run([selected, "-m", "pip", "--version"], 60)
            run([selected, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", *missing], 600)
            installed = True
        status = probe(selected, required)
        if not ready(status):
            raise RuntimeError("Dependencies still unavailable after installation: " + json.dumps(status))
    external = ["Confirm target Unity Editor, UGUI, and the selected asset/save/capture operations."]
    if args.source in ("lanhu", "figma"):
        external.append("Discover and verify authorized " + args.source + " connector access to the supplied design.")
    if args.source == "psd":
        external.append("Open the supplied PSD and compare actual layer rendering with its composite/reference.")
    print(json.dumps({"source": args.source, "python": str(selected), "dependencies": status,
                      "python_dependencies_ready": ready(status), "installed": installed,
                      "external_checks_required": external}, ensure_ascii=False, indent=2))
    return 0 if ready(status) else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"python_dependencies_ready": False, "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)
