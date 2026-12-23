"""Create an audit workbook or check its evidence declarations. Python 3.9+."""
import argparse
import csv
import json
import os
import re
from collections import Counter
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
FIELDS = "专项 名称 用例编号 检查点 前置 输入 预期及判据 环境 实测 原版证据 运行证据 结论 等级 问题编号 修复记录 复测证据 回归证据 理由或补验条件".split()
RESULTS = "一致 实跑通过 差异 失败 未验证 不适用".split()
with (ROOT / "references/areas.tsv").open(encoding="utf8") as f:
    AREAS = {k: (name, prompt) for k, name, prompt in list(csv.reader(f, delimiter="\t"))[1:]}


with (ROOT / "references/extensions.tsv").open(encoding="utf8") as f:
    EXTENSIONS = list(csv.reader(f, delimiter="\t"))[1:]

# Candidate mechanics only. Scan first-party source, never execute project code.
SIGNALS = {
    "puzzle": r"match3|matchthree|solitaire|puzzleboard|levelsolver|sortpuzzle|sudoku|tilematch|puzzlegame",
    "spin": r"slotreel|slotmachine|slotsreel|spinoutcome|spinweight|autospin|bonusspin|wheeloffortune|luckywheel",
    "idle": r"idleincome|offlineincome|idleproduction|parkvisitor|visitorqueue|customerqueue|parkcoin|productioncycle|tycoonmanager",
    "world": r"navmeshagent|navmeshpath|pathfinding|crowdnavigation|parknavigation|visitorpath|npcnavigation|astarpath",
    "building": r"buildingprogression|buildingupgrade|upgradebuilding|buildinglevel|houseupgrade|facilityupgrade|parkupgrade",
    "map": r"catanmap|catanprogression|hextile|tileunlock|unlocktile|fliptile|tileflip|hexgrid|mapexploration|mapregion",
    "camera": r"camerafollow|followcamera|camerazoom|zoomcamera|cameranavigation|cameracontroller|camerafocus|cinemachinevirtualcamera|camerarig",
}


def detect(project):
    if not project.is_dir():
        raise SystemExit(f"项目目录不存在 {project}")
    root = project / "Assets" if (project / "Assets").is_dir() else project
    ignored = set("library temp obj builds build vendor thirdparty plugins editor tests node_modules packages dist".split())
    patterns = {key: re.compile(expr) for key, expr in SIGNALS.items()}
    found = {}
    for parent, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in ignored)
        for name in sorted(files):
            path = Path(parent) / name
            if path.suffix.lower() not in {".cs", ".lua", ".gd", ".ts", ".js", ".cpp", ".h", ".java", ".kt"}:
                continue
            if path.is_symlink() or name.lower().startswith("editor") or name.endswith((".min.js", ".d.ts", "Acceptance.cs", "Tests.cs")):
                continue
            try:
                with path.open(encoding="utf8", errors="ignore") as f:
                    source = (path.stem + " " + f.read(262144)).lower().replace("_", "")
            except OSError as exc:
                print("跳过", exc)
                continue
            for key, pattern in list(patterns.items()):
                match = pattern.search(source)
                if match:
                    found[key] = f"{path.relative_to(project)} ({match.group()})"
                    del patterns[key]
            if not patterns:
                return found
    return found


def catalog(name):
    with (ROOT / "references" / name).open(encoding="utf8", newline="") as f:
        return list(csv.reader(f, delimiter="\t"))[1:]


INVENTORIES = {k: (name, fields.split()) for k, name, fields in catalog("inventories.tsv")}
POINTS = catalog("checkpoints.tsv")


SERVICES = {
    "transactions": ("14-02",),
    "ads": ("14-03", "14-04"),
    "entitlements": ("14-05",),
    "remote-config": ("14-06",),
    "events": ("14-07",),
}


def requirements(keys, profiles, include=()):
    optional = {code for codes in SERVICES.values() for code in codes}
    enabled = {code for service in include for code in SERVICES[service]}
    points = {k: {} for k in keys}
    for code, label, prompt in POINTS:
        k = code[:2]
        if code in optional and code not in enabled:
            continue
        if code == "14-08" and "transactions" in include:
            continue
        if k in points:
            points[k][code] = (label, prompt)
    numbers = Counter()
    for tag, title, k, point in EXTENSIONS:
        if tag in profiles and k in points:
            numbers[k, tag] += 1
            code = f"{k}-{tag}-{numbers[k, tag]:02d}"
            points[k][code] = (title, point)
    return points


def columns(k):
    return ["用例编号", *INVENTORIES[k][1], "检查点编号", "判据类型"]


def criterion(k, code):
    if code == "14-08":
        return "项目指标"
    return "项目指标" if k in ("16", "17", "18") and code != "18-02" else "原版对比"


STAGES = catalog("stages.tsv")
STAGE_FIELDS = "阶段 任务 关联专项 版本或输入 产物或证据 结果说明 状态".split()


def check_stages(path, full, errors):
    if not path.is_file():
        errors.append("还原任务缺少 stages.csv")
        return
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        if next(rows, []) != STAGE_FIELDS:
            errors.append("阶段表列名错误")
            return
        records = list(rows)
    if [row[:3] for row in records] != STAGES:
        errors.append("还原阶段缺失、重复、乱序或关联专项被改动")
    for i, row in enumerate(records, 2):
        if len(row) != len(STAGE_FIELDS) or not all(value.strip() for value in row):
            errors.append(f"stages.csv 第{i}行缺少记录或列数错误")
        elif row[-1] not in ("完成", "未验证", "阻断", "差异"):
            errors.append(f"stages.csv 第{i}行状态无效")
        elif full and row[-1] != "完成":
            errors.append(f"还原阶段 {row[0]} {row[-1]}，不能全量通过")


def list_extensions(selected, profiles):
    """Preview candidates without reading a project or creating an audit."""
    keys = list(dict.fromkeys(k.zfill(2) for k in selected))
    if set(keys) - AREAS.keys():
        raise SystemExit("专项编号范围 01–18")
    base = requirements(keys, ())
    candidates = requirements(keys, profiles or SIGNALS)
    for key in keys:
        extra = [code for code in candidates[key] if code not in base[key]]
        print(key, "候选扩展", len(extra), "按实际玩法选择")
        for code in extra:
            print(code, *candidates[key][code], sep="\t")


def init(folder, selected, project=None, profiles=None, reverse=False, include=()):
    if reverse and (selected or project):
        raise SystemExit("--reverse 按原版初始化十八项，请省略专项编号和 --project，按需使用 --profiles")
    keys = list(dict.fromkeys(k.zfill(2) for k in selected)) or list(AREAS)
    if set(keys) - AREAS.keys():
        raise SystemExit("专项编号范围 01–18")
    active = detect(project) if project else dict.fromkeys(profiles or [], "指定")
    if project and not active:
        print("未识别已知玩法，请结合实际入口补充检查点")
    for key, evidence in active.items():
        print(key, evidence)
    include = list(dict.fromkeys(include))
    points = requirements(keys, active, include)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "cases.csv"
    report = folder / "报告.md"
    scope = folder / "scope.json"
    stages = folder / "stages.csv"
    if any(p.exists() for p in [stages, target, report, scope, *(folder / name for name, _ in INVENTORIES.values())]):
        raise SystemExit("目标已有记录，请使用新的验收目录")
    with scope.open("x", encoding="utf8") as f:
        json.dump(dict(areas=keys, profiles=list(active), reverse=reverse, include=include), f, indent=2)
    if reverse:
        with stages.open("x", encoding="utf-8-sig", newline="") as f:
            stage_writer = csv.writer(f)
            stage_writer.writerow(STAGE_FIELDS)
            for stage in STAGES:
                stage_writer.writerow(stage + ["", "", "", "未验证"])
    with target.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for k in keys:
            path = folder / INVENTORIES[k][0]
            with path.open("x", encoding="utf-8-sig", newline="") as out:
                inventory = csv.DictWriter(out, fieldnames=columns(k))
                inventory.writeheader()
                for code, (label, prompt) in points[k].items():
                    writer.writerow(dict(专项=k, 名称=AREAS[k][0], 用例编号=code,
                                         检查点=f"【{label}】{prompt}", 结论="未验证", 等级="D"))
                    item = dict(用例编号=code, 检查点编号=code, 判据类型=criterion(k, code))
                    if k == "08":
                        item["分类"] = label
                    inventory.writerow(item)
    copyfile(ROOT / "assets/report.md", report)
    with report.open("a", encoding="utf8") as f:
        f.write("\n## 本次专项清单索引\n")
        f.write("- 明确启用的可选服务为 " + ("、".join(include) or "无") + "。其余可选服务不计入本次还原及验收。\n")
        if "14" in keys and "transactions" not in include:
            f.write("- 商店商品默认点击直接领取，按项目指标核对发放与存档。\n")
        for k in keys:
            name = INVENTORIES[k][0]
            f.write(f"- {k} {AREAS[k][0]} [{name}]({name})，起始检查点 {len(points[k])} 个\n")
        if active:
            f.write("\n## 类型识别线索（待复核，仅展开所选编号）\n")
            for tag, evidence in active.items():
                f.write(f"- {tag} — {evidence}\n")
    print(target, "专项数", len(keys), "起始检查点", sum(map(len, points.values())))


def load_scope(folder):
    try:
        scope = json.loads((folder / "scope.json").read_text(encoding="utf-8-sig"))
        keys, profiles = scope["areas"], scope["profiles"]
        for items, allowed in ((keys, AREAS), (profiles, SIGNALS)):
            if not isinstance(items, list) or len(items) != len(set(items)) or set(items) - allowed.keys():
                raise ValueError
        reverse = scope.get("reverse", False)
        if not isinstance(reverse, bool) or (reverse and set(keys) != AREAS.keys()):
            raise ValueError
        # Historical scopes predate opt-in and required 14-01 through 14-07.
        include = scope.get("include", list(SERVICES))
        if not isinstance(include, list) or len(include) != len(set(include)) or set(include) - SERVICES.keys():
            raise ValueError
        if not keys:
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit("scope.json 缺失或范围无效，请从原始验收范围重新初始化并迁移记录")
    return requirements(keys, profiles, include), reverse, "include" not in scope


def check_inventory(folder, k, points, cases, full, errors, legacy=False):
    path = folder / INVENTORIES[k][0]
    if not path.is_file():
        errors.append(f"{k} 缺少专项清单 {path.name}")
        return
    listed, covered = set(), set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        fields = columns(k)
        if legacy and k == "14":
            fields[1:-2] = "商品广告或活动 配置来源与分组 环境与回调序列 权益与补偿".split()
        if rows.fieldnames != fields:
            errors.append(f"{path.name} 列名或顺序错误")
            return
        for i, row in enumerate(rows, 2):
            loc = f"{path.name} 第{i}行"
            missing = [field for field in fields if not (row[field] or "").strip()]
            if None in row or missing:
                errors.append(f"{loc} 多列或缺少字段 {'、'.join(missing)}")
                continue
            uid, code, mode = (row[field].strip() for field in ("用例编号", "检查点编号", "判据类型"))
            if uid in listed:
                errors.append(f"{loc} 编号重复 {uid}")
            listed.add(uid)
            if code not in points:
                errors.append(f"{loc} 不属于本专项的检查点 {code}")
            covered.add(code)
            if mode not in ("原版对比", "项目指标") or (criterion(k, code) == "原版对比" and mode != "原版对比"):
                errors.append(f"{loc} 判据类型错误或降低原版对比要求 {uid}")
            result = cases.get(uid)
            if full and result == "实跑通过" and mode == "原版对比":
                errors.append(f"{loc} {uid} 仅项目实跑，缺原版一致证据")
    for uid in sorted(listed - cases.keys()):
        errors.append(f"{path.name} 缺少对应 {k} 用例 {uid}")
    for uid in sorted(cases.keys() - listed):
        errors.append(f"{path.name} 清单漏项 {uid}")
    for code in sorted(points.keys() - covered):
        errors.append(f"{path.name} 缺少强制检查点 {code} {points[code][0]}")
    print(k, path.name, "清单条数", len(listed), "结论", dict(Counter(cases.values())))


def check(path, full=False):
    points, reverse, legacy = load_scope(path.parent)
    cases = {k: {} for k in points}
    seen, areas, counts, errors = set(), set(), Counter(), []
    stages = path.with_name("stages.csv")
    if reverse:
        check_stages(stages, full, errors)
    elif stages.exists():
        errors.append("stages.csv 与范围声明不符")
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != FIELDS:
            raise SystemExit("列名或顺序与模板不一致")
        for i, raw in enumerate(rows, 2):
            if None in raw or None in raw.values():
                errors.append(f"第{i}行列数错误")
                continue
            r = {k: v.strip() for k, v in raw.items()}
            key, uid, result = r["专项"].zfill(2), r["用例编号"], r["结论"]
            problems = []
            expected_name = "商城、广告与运营配置" if legacy and key == "14" else AREAS.get(key, ("",))[0]
            if key not in AREAS or r["名称"] != expected_name:
                problems.append("专项与名称不匹配")
            if not uid or uid in seen:
                problems.append("编号为空或重复")
            seen.add(uid)
            areas.add(key)
            if key not in points:
                problems.append("专项超出 scope.json 范围")
            else:
                cases[key][uid] = result
            if full and result in ("失败", "差异", "未验证"):
                problems.append(f"{result} 阻止全量通过")
            counts[result] += 1
            if result not in RESULTS:
                problems.append("结论不合法")
            if result != "不适用" and r["等级"] not in list("ABCD"):
                problems.append("等级不合法")
            required = ["检查点"]
            if result in ("未验证", "不适用"):
                required.append("理由或补验条件")
            else:
                required += "前置 输入 预期及判据 环境 实测 运行证据".split()
            if result in ("一致", "差异") or r["等级"] == "A":
                required += ["原版证据", "运行证据"]
            if result == "一致" and r["等级"] != "A":
                problems.append("一致需 A 级证据")
            if result in ("差异", "失败") or r["修复记录"]:
                required.append("问题编号")
            if r["修复记录"] and result in ("一致", "实跑通过"):
                required += ["复测证据", "回归证据"]
            problems += ["缺少"+k for k in required if not r[k]]
            if problems:
                errors.append(f"第{i}行 {uid} " + "，".join(problems))
    for k, (name, _) in INVENTORIES.items():
        if k in points:
            check_inventory(path.parent, k, points[k], cases[k], full, errors, legacy)
        elif path.with_name(name).exists():
            errors.append(f"存在范围外清单 {name}")
    if full and (points.keys() != AREAS.keys() or areas != AREAS.keys()):
        errors.append("全量验收须登记 01–18")
    if full and counts["不适用"] == len(seen):
        errors.append("全部不适用不能宣称全量通过")
    if not seen:
        errors.append("无用例")
    print("结论分布", dict(counts), "未登记专项", sorted(AREAS.keys()-areas))
    if errors:
        raise SystemExit("\n".join(errors))
    print("记录结构检查通过，证据真实性和验收结论仍需核验")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    preview = commands.add_parser("extensions", help="只读列出选中专项的候选玩法扩展")
    preview.add_argument("areas", nargs="+")
    preview.add_argument("--profiles", nargs="+", choices=sorted(SIGNALS))
    create = commands.add_parser("init")
    create.add_argument("folder", type=Path)
    create.add_argument("areas", nargs="*")
    create.add_argument("--reverse", action="store_true", help="按原版初始化十八项及 REA 到 Unity 的阶段表")
    create.add_argument("--include", nargs="+", choices=sorted(SERVICES), default=[],
                        help="仅启用用户明确要求的服务，可多选。默认商店点击直接领取")
    mode = create.add_mutually_exclusive_group()
    mode.add_argument("--project", type=Path, help="扫描项目源码，按玩法追加用例")
    mode.add_argument("--profiles", nargs="+", choices=sorted(SIGNALS), help="明确指定一个或多个玩法")
    verify = commands.add_parser("check")
    verify.add_argument("csv", type=Path)
    verify.add_argument("--full", action="store_true", help="检查十八项清单及全量通过条件")
    args = parser.parse_args()
    if args.cmd == "extensions":
        list_extensions(args.areas, args.profiles)
    elif args.cmd == "init":
        init(args.folder, args.areas, args.project, args.profiles, args.reverse, args.include)
    else:
        check(args.csv, args.full)
