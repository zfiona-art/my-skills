# 游戏逆向、Unity 还原与分阶段验收

在 Codex 中用 `$game-reverse` 调用。提供游戏包文件、下载链接或网页入口时，默认按[逆向与还原规程](references/reconstruction.md)用 REA 分析来源，建立清单，默认按 [$game-refactor](../game-refactor/SKILL.md) 的[现行规范](../game-refactor/references/unity-frame-demo.md#默认迁移规范)参考 `unity_frame_demo` 新建 Unity 工程，分批实现、验收、修复并复测。也支持已有工程验收。已有工程需要架构迁移时可调用 `$game-refactor`。

商店默认点击商品直接领取并保存。交易、广告、活动、远程配置、权益默认不还原也不验收。只有明确要求时才按项启用，例如 `python3 scripts/audit.py init 输出目录 --include ads events` 只额外启用广告和活动。详见 [范围规则](SKILL.md#商店与可选范围)。

默认只做短时验证，包含全量验收和真机回归。需要长测时请明确写出，例如“额外连续运行 30 分钟，记录内存变化”。

默认执行[十八项独立清单](references/checklists.md)，包含[动画全量验收](references/animation.md)。全量生成 18 个专项 CSV，单项仅生成选中项。先按来源展开清单并保存基线，再实测。

项目自有测试代码按运行环境放入 `Assets/Tests/Runtime` 和 `Assets/Tests/Editor`，非代码测试资源独立放入 `Assets/Tests/Fixtures`。正式包不得包含测试代码或测试资源。验收时分别核实正式构建产物与资源包内容。

## 快速开始

### Android 原生库与 WSL2

在 Windows 上使用 [apk_so.py](scripts/apk_so.py) 将 APK 中指定的原生库交给 WSL2 的 REA 和 Ghidra。要求 Python 3.9+、名为 `REA` 的 WSL2 发行版和 Linux 入口 `/usr/local/bin/rea`。其他发行版可传 `--distro 名称`。

在 PowerShell 中将示例 APK 路径和成员名换成实际值。分包应用应选择包含目标 ABI 的 APK。

```powershell
$script = "$HOME/.codex/skills/miro/game-reverse/scripts/apk_so.py"
$apk = 'D:\Builds\demo.apk'
tar -tf $apk | Select-String '^lib/[^/]+/.*\.so$'
wsl.exe -d REA --cd / --exec /usr/local/bin/rea doctor --provider ghidra --json
python $script $apk lib/arm64-v8a/libexample.so
```

默认生成原生库概览。需要核对已知函数时可追加 `--procedure 函数名`。工具只临时提取一个成员并校验 ELF 架构，不安装 APK。标准错误输出成员名和哈希，标准输出为 REA 结果。请保存结果供复核，临时文件会随命令结束清理。仅列出文件或读到 DEX 不能证明原生行为。

### 调用示例

打开目标项目，按需要复制一段话。若有原版录屏、参考工程或指定测试设备，在请求里附上路径或名称。

**从包文件或链接开始**

```text
使用 $game-reverse 还原 /绝对路径/游戏.apk，新建 Unity 工程并在开发过程中完成验收。
```

```text
使用 $game-reverse 还原这个游戏 <游戏链接>
```

**只读检查，先看风险**

```text
使用 $game-reverse 对当前 Unity 工程做只读验收。
列出影响、证据、风险、验收优先级与验证方法。不要启动编辑器或修改工程。
```

**全量验收，修复后复测**

```text
使用 $game-reverse 执行 18 项验收。用隔离存档在 Unity 里实跑，
将操作成功、失败、取消和中断恢复与原版录屏逐帧对比。
直接修复有证据的差异并复测，交付报告、对比视频和未验证清单。
保留当前架构，不迁移框架。
```

**只复查操作与结算**

```text
使用 $game-reverse 检查 07、08、09、10。
从最后一次输入跟到下一关可操作，检查错误回弹、粒子、音效、震动、
续关和重复领奖。先报告差异，不改源工程。
```

## 选哪些专项

| 编号 | 验收内容 |
| --- | --- |
| 01–04 | 工程与资源、关卡数据、核心与特殊规则、随机难度和可解性 |
| 05–08 | UI 视觉、流程状态、操作反馈、动画粒子与 Shader |
| 09–12 | 音效与震动、胜败结算、引导解锁、数值和经济 |
| 13–16 | 存档恢复、商店直领及明确启用的服务、多语言及设备适配、性能与资源管理 |
| 17–18 | 工程构建、原版对比、真机验证与差异复测 |

详见 [18 项检查点](references/areas.tsv) 和 [动态验收规程](references/runtime.md)。

## 手动运行工具

脚本使用 Python 3.9 及以上版本和标准库。以下命令适用于 macOS 和 Linux。先在目标工程根目录打开终端，再执行以下初始化命令。每次运行使用新的临时目录，长期保留的证据请另行归档。

```sh
project="$PWD"
skill="${CODEX_HOME:-$HOME/.codex}/skills/miro/game-reverse"
out="$(mktemp -d)"
echo "$out"
# 新建还原任务按 REA 结果选择玩法，此处示例为解谜
python3 "$skill/scripts/audit.py" init "$out/reverse" --reverse --profiles puzzle
# 以下为已有工程的独立示例
python3 "$skill/scripts/audit.py" init "$out/full" --project "$project"
python3 "$skill/scripts/audit.py" init "$out/feedback" 07 08 09 10 --project "$project"
```

默认由 Skill 根据项目玩法扩展。手动使用 `--project` 时按源码名称和每个文件前 262144 个字符预选，Unity 工程扫描 Assets，跳过常见第三方和编辑器目录。复核报告中的命中来源。已知玩法可改用 `--profiles spin idle world building map camera` 指定组合，解谜类用 `--profiles puzzle`。详见[扩展检查点](references/extensions.tsv)。不带选项保留原有基础模式。

生成的 `cases.csv` 按[基础检查点](references/checkpoints.tsv)生成起始记录，匹配的子专项追加在对应编号下。按操作分支展开，一条用例只判定一种结果。填写唯一编号、前置条件、输入、判据、实测和证据后再检查。初始行缺少未验证理由，直接检查会报缺项。

```sh
python3 "$skill/scripts/audit.py" check "$out/full/cases.csv"
python3 "$skill/scripts/audit.py" check "$out/full/cases.csv" --full
```

新建还原任务将检查命令中的 full 目录换为 reverse，保留全量检查参数 `--full`。普通检查核对所选专项的清单与用例，允许保留有依据的失败和未验证。全量另加 `--full` 检查通过条件。旧记录保留原目录，在新目录按清单规程迁移补验。

## 如何读结果

| 文件 | 用途 |
| --- | --- |
| `stages.csv` | 新建还原任务使用 `--reverse` 生成，记录 REA 基线、工程创建和各批次证据。脚本本身不执行逆向或建工程 |
| `scope.json`、[专项 CSV](references/inventories.tsv) | 保存所选专项及玩法，每个检查点按实际对象与分支拆分，双表用例编号一一对应 |
| `cases.csv`、`报告.md` | 初始化生成用例表和[报告模板](assets/report.md)，实测后填写 |
| `未验证.md` | 验收时另行整理缺失证据、原因及补验条件 |

**实跑通过**表示当前项目达到了明确预期。**一致**还需可追溯的原版依据和同条件对比。例如记录到音效播放请求只能证明调用发生；没有参考音轨时，原版声音一致性仍需标为未验证。重构前后行为保持一致也不能单独证明与原版一致。

脚本负责生成清单和检查记录。Unity 实跑、视频采集、逐帧分析与真机测试由 Codex 按项目环境执行。报告需注明实际做到哪一层。完整流程见 [SKILL.md](SKILL.md)，证据分级见[执行与判据](references/execution.md)。

## Windows 下为已有工程准备验收表

在 Unity 项目根目录打开 PowerShell。以下命令会建立一套独立记录，适合在测试前核对覆盖范围。

```powershell
$skill = Join-Path $HOME '.codex/skills/miro/game-reverse'
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$skill/scripts/audit.py" init "$out" --project "$PWD"
```

打开输出目录，核对自动识别的玩法，按[用例规则](references/cases.md)填写实测结果与证据。在同一终端运行 `python "$skill/scripts/audit.py" check "$out/cases.csv" --full` 检查全量记录。缺少参考录屏时，单独列出无法对比的动画和补录条件。
