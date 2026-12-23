# 工程重构 · game-refactor

在 Codex 打开目标 Unity 工程，通过 `$game-refactor` 调用。建议提供参考工程路径、目标平台、需保留的行为和已有测试入口。

重构和还原默认按[Scripts 分类和命名规范](references/frame-code.md#scripts-目录分类与脚本命名)组织业务脚本，保留原 .meta 和序列化引用。Scripts/UI 按职责并入 View 等目录，Frame 项目执行[UI 预制体脚本与 Frame 复用](references/frame-code.md#ui-预制体脚本与-frame-复用)，逐页核对唯一绑定、生成幂等与运行生命周期。

项目自有测试代码按运行环境放入 `Assets/Tests/Runtime` 和 `Assets/Tests/Editor`，非代码测试资源独立放入 `Assets/Tests/Fixtures`。正式包不得包含测试代码或测试资源。详见[测试归档与发布隔离](references/frame-code.md#tests-测试归档与发布隔离)。

执行重构或全量 UI 验收时，必须在目标工程当前 Unity 编辑器中重载 Main，以固定 750×1624 进入 Play Mode，逐个打开所有页面、弹窗和运行时动态 UI，检查实际布局、动画、边界、遮挡和点击命中，交付[逐页截图和验收证据](references/editor-acceptance.md#全量-ui-适配与逐页截图验收)。

默认只做短时验证，包含全量验收和真机回归。需要长测时请明确写出，例如“额外连续运行 30 分钟，记录内存变化”。

3D 游戏的 Main 增加 Game 根节点，环境和其他 3D 预制体按分类存放在 `Assets/GameRes/Prefabs/` 下，通过 YooAsset 动态加载到 Game。见[3D 游戏场景](references/frame-layout.md#3d-游戏场景)。

禁止保留或重新生成 `Assets/GameRes/Original`，包括空目录和残留目录 .meta。游戏音乐、音效和语音统一放 `Assets/GameRes/Audio/`，禁止放入 `Assets/Arts/Audio/`。运行时配置归 `GameRes/Config`，仅供编辑器重建的源数据移到工程根目录 `SourceData/`，排除正式包。详见[资源分区与验收](references/migration.md#资源分区与验收)。

## 使用示例

**先做只读审计**

```text
使用 $game-refactor 只读检查当前工程。核对模块依赖、资源引用和 UI 绑定，
按影响排序，给出位置、风险、迁移计划和验证方法，不启动 Unity、不改工程。
```

**按阶段执行**

```text
使用 $game-refactor 参考 unity_frame_demo 重构当前 Unity 工程。
先保存运行基线，按依赖顺序迁移，每阶段实跑回归。
保留业务、数值、存档、SDK 和美术。交付改动清单与未验证项。
```

**局部重构**

```text
使用 $game-refactor 只处理第 8 阶段的对象池和增量刷新。
复测快速切页、反复租还、异步加载晚到，记录内存变化。
```

## 11 个阶段

框架 → 启动 → 资源 → UI → 消息 → 数据 → 预制体 → 高频刷新 → 表现 → 本地化 → 收尾。按项目需要选择阶段。[迁移清单](references/migration.md) 列出了各阶段的处理范围和验证方法。

## 命令行

使用 Python 3.9 及以上版本和标准库。在 Unity 工程根目录运行下列命令。输出目录放在工程外，使用前确认目标路径。

```sh
project="$PWD"
skill="${CODEX_HOME:-$HOME/.codex}/skills/miro/game-refactor"
out="$(mktemp -d)"
echo "$out"
python3 "$skill/scripts/audit_unity.py" "$project" --json
python3 "$skill/scripts/refactor.py" "$project" "$out/before"
# 完成已授权的修改后再运行下一条
python3 "$skill/scripts/refactor.py" "$project" "$out/after" --baseline "$out/before/unity.json"
```

脚本只读扫描工程并生成记录。默认分析 Assets/Scripts，其他目录用可重复的 `--scripts` 指定，前后范围须一致。目录清理和资源移动需先核实所有引用。详见 [执行规程](references/unity.md)。

| 输出 | 用途 |
|---|---|
| unity.json | 静态检查候选、路径和扫描范围 |
| phases.csv | 11 阶段的风险、回退点和回归记录，关联专项见[编号索引](references/areas.md) |
| changes.json | 指定基线后比较新增、消失、保留的候选项 |
| 重构报告.md | 记录核实结果、改动、实测证据与未验证项的模板 |

重构前后行为保持和原版一致性分别判定。若需游戏还原度验收，可另行调用 `$game-reverse`。

## Windows 下建立重构基线

在 Unity 工程根目录打开 PowerShell，运行以下命令。输出写入独立的临时目录，保留其中的 `unity.json` 供重构后对比。

```powershell
$skill = Join-Path $HOME '.codex/skills/miro/game-refactor'
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$skill/scripts/refactor.py" "$PWD" "$out/before"
```

先核实候选项，再决定修改范围。完成修改后在同一终端运行 `python "$skill/scripts/refactor.py" "$PWD" "$out/after" --baseline "$out/before/unity.json"`。对照差异表复查引用和行为，按[编辑器验收](references/editor-acceptance.md)记录实际结果。
