# PSD 游戏界面换肤 · psd-ui-reskin

## Windows 下检查原稿

准备 8 位 RGB 分层 PSD 和目标主题。安装 uv 后，在 PowerShell 中运行以下命令读取图层结构，替换示例文件路径。

```powershell
$skill = Join-Path $HOME '.codex/skills/miro/psd-ui-reskin'
uv run "$skill/scripts/reskin.py" inspect "D:/Design/原稿.psd"
```

保留现有布局时选[逐层替换](references/layers.md)，需要改变整页构图时选[整页重绘](references/pages.md)。每份原稿单独获取图层编号。检查[隐藏状态](references/states.md)中的选中、禁用等分支，确保导出后恢复原有开关。

每个主题从原稿独立生成，交付同名分层 PSD 和 `总览.jpg`。按[回读流程](references/delivery.md)重新打开文件，核对可编辑文字、图标和状态。完整要求见 [SKILL.md](SKILL.md)。

## macOS 安装


将完整的 **psd-ui-reskin** 文件夹复制到下表位置，保留里面的 `SKILL.md`、`references/` 和 `scripts/`。

每个客户端任选一种安装位置。将 `~/Documents/游戏项目` 替换为实际项目目录。

| 客户端 | 项目安装（仅当前游戏） | 个人安装（所有游戏共用） |
| --- | --- | --- |
| Codex | `~/Documents/游戏项目/.agents/skills/psd-ui-reskin` | `~/.agents/skills/psd-ui-reskin` |
| Claude Code | `~/Documents/游戏项目/.claude/skills/psd-ui-reskin` | `~/.claude/skills/psd-ui-reskin` |

在访达按 `⌘⇧G` 可输入路径。缺少的目录可手动创建；安装后，最后一级 `psd-ui-reskin` 目录下应能直接看到 `SKILL.md`。

新电脑先装好 [uv](https://docs.astral.sh/uv/getting-started/installation/)，在终端执行一次 `uv python install 3.12`。把分层 PSD 放进游戏项目，再用对应客户端打开该项目。

## Codex 驱动 prompt

**自选主题**

```text
用 $psd-ui-reskin 为「原稿.psd」设计两套适合该游戏、风格明显不同的新主题，重绘全部画板，导出分层 PSD 和总览图，回读验收。
```

**指定主题**

```text
用 $psd-ui-reskin 分别以「海底潜航」和「剪纸影戏」重绘「原稿.psd」的全部画板，每套导出分层 PSD 和总览图，回读验收。
```

## Claude Code 驱动 prompt

**自选主题**

```text
/psd-ui-reskin 为「原稿.psd」设计两套适合该游戏、风格明显不同的新主题，重绘全部画板，导出分层 PSD 和总览图，回读验收。
```

**指定主题**

```text
/psd-ui-reskin 分别以「海底潜航」和「剪纸影戏」重绘「原稿.psd」的全部画板，每套导出分层 PSD 和总览图，回读验收。
```

将「原稿.psd」换成实际文件名。指定主题时，把示例中的两个主题名换成你想要的风格。
