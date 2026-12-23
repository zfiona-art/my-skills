---
name: gen-unity-prefab
description: Unity GameRes 纹理自动导入、TextureImportSettings 配置与验收，或将 PSD、蓝湖、Figma 或高清稿制作成 Unity UGUI 预制体，处理切图、九宫格、命名、Spine 材质、多分辨率安全区与实拍验收。业务脚本和绑定用 gen-unity-script。
---

# 生成 UGUI 预制体、素材与布局验收

## 任务分流

先看任务。仅配置 GameRes 纹理自动导入时，直接读下方导入步骤与[导入规范](references/texture-import-settings.md)。未确认 Frame 或 Spine 时不提前读 frame-layout、设计来源和 UI 文档。

目标使用 unity_frame_demo 或同源 Frame 时，先按本次任务读 [Frame 项目约定](references/frame-layout.md)的相关条款，纯导入只查资源分区。涉及 Spine 材质、Alpha 或导入时，即便非 Frame 项目也查其中 Spine 条款，以项目约定为准。保留目标项目明确的覆盖配置。仅用户要求跨模块重构时参见 [game-refactor](../game-refactor/SKILL.md)。

先判断本次任务，只读取和执行对应分支；混合任务组合所需步骤。

| 任务 | 执行范围与验收 |
| --- | --- |
| 独立 GameRes 纹理导入 | 检查目标 Editor、现有导入器、资源路径和例外，执行“GameRes 纹理导入”及其参考中的安装/导入验证。不要求设计稿、UGUI 页面、字体、切图、布局、两种宽高比或逐页截图，不运行图像依赖准备工具 |
| UGUI 预制体制作、切图或布局 | 执行下方三步 UI 流程，并按实际资源需要执行 GameRes 纹理导入流程。交付目标 Canvas 下可预览的预制体和素材；先规划共享素材、制作样板并按适配矩阵核对像素与手机/iPad 宽高比，再处理其余页面 |

所有分支先读取项目规则、Editor 版本、包与相关现有实现，保留既有 GUID 和项目定制。纯导入分支完成各自参考的验证后，交付修改路径、设置与验证结果；后文设计输入、素材、布局、安全区及逐页验收仅适用于 UGUI 制作分支。

## GameRes 纹理导入

When a task imports or prepares GameRes textures, ensure equivalent texture import tooling is present. Reuse the project's existing `TextureImportSettings` before adding a second postprocessor. Read [references/texture-import-settings.md](references/texture-import-settings.md) for the source rules, target-platform checks, and installation. The reusable template is [assets/Editor/TextureImportSettings.cs](assets/Editor/TextureImportSettings.cs); use `scripts/install_texture_import_settings.py --project <unity-project-root>` after checking the target project's conventions. Preserve the `/GameRes/` scope, single-Sprite import, Pixels Per Unit fixed at 100, disabled mipmaps, source-size-based Max Size (next power of two of the longest source dimension, capped at 1024), and current-platform ASTC 4×4 rule unless the target task requires adaptation. Do not rewrite unrelated existing importers or bulk reimport the project merely to install the helper.

GameRes 导入器按需保留在项目的 Editor 目录。

## UGUI 制作必经步骤

1. 先读[项目边界与输入预检](references/ui-input.md)，只准备实际来源和版本所需依赖。仅做视觉、布局与必要适配，不生成业务脚本或字段绑定。
2. 制作前读[共享切图与预制体制作](references/ui-build.md)，执行其中的结构命名和适配规范。素材缺损、遮挡或无法干净分离且无完整替代时执行局部补绘与回贴验收。
3. 样板制作前读[样板、全量验收与交付](references/ui-acceptance.md)。先过 Inspector 和手机/iPad 矩阵再批量制作，逐页逐状态重载实拍，复查全部切图和长句并交付报告。
