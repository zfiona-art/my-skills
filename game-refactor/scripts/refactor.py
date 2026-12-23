"""Generate Unity migration phases and compare read-only scans. Python 3.9+."""
import argparse
import csv
from collections import Counter
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]


def unity(project, folder, scripts, baseline):
    import json
    import subprocess
    import sys
    project = project.resolve()
    folder = folder.resolve()
    if folder == project or project in folder.parents:
        raise SystemExit("请使用 Unity 工程外的独立输出目录")
    args = [sys.executable, str(ROOT / "scripts/audit_unity.py"), str(project), "--json"]
    for directory in scripts:
        args.extend(["--scripts", directory])
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf8")
    if result.returncode:
        raise SystemExit(result.stderr)
    data = json.loads(result.stdout)
    data["scope"] = sorted(set(scripts or ["Assets/Scripts"]))
    difference = None
    if baseline:
        old = json.loads(baseline.read_text(encoding="utf8"))
        if old.get("scope") != data["scope"]:
            raise SystemExit("基线缺少扫描范围或与当前范围不同")

        def indexed(report):
            return Counter((r["kind"], r["path"], r["detail"]) for r in report["candidates"])

        before, after = indexed(old), indexed(data)
        difference = {"新增候选": list((after-before).elements()),
                      "消失候选": list((before-after).elements()),
                      "保留候选": list((before & after).elements())}
    mapping = ["01 17", "06 13 17", "01 16 17", "05 06 07 15", "06 07 09",
               "02 03 04 10 11 12 13 14", "01 05 07 15 17", "06 08 16",
               "07 08 09 10", "05 11 15", "01 16 17 18"]
    stages = [line.strip("|").split("|") for line in
              (ROOT / "references/migration.md").read_text(encoding="utf8").splitlines()
              if line.startswith("| ") and line[2:3].isdigit()]
    if len(stages) != len(mapping):
        raise SystemExit("迁移阶段映射需更新")
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "unity.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    if difference is not None:
        (folder / "changes.json").write_text(json.dumps(difference, ensure_ascii=False, indent=2), encoding="utf8")
    with (folder / "phases.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("阶段 关联专项 范围 验证 处置 问题编号 回退点 关联用例 实测证据".split())
        for stage, keys in zip(stages, mapping):
            name, scope, tests = [cell.strip() for cell in stage]
            writer.writerow([name, keys, scope, tests, "待核实", "", "", "", ""])
    copyfile(ROOT / "assets/report.md", folder / "重构报告.md")
    print(folder, "候选数", len(data["candidates"]), "阶段数", len(stages))


if __name__ == "__main__":
    scan = argparse.ArgumentParser(description=__doc__)
    scan.add_argument("project", type=Path)
    scan.add_argument("folder", type=Path)
    scan.add_argument("--scripts", action="append", default=[])
    scan.add_argument("--baseline", type=Path)
    args = scan.parse_args()
    unity(args.project, args.folder, args.scripts, args.baseline)
