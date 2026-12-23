---
name: gen-unity-script
description: 生成或修改 Unity C#、组件工具（含 GetOrAddComponent）、生成器、适配代码及 UGUI View、Item 业务脚本，执行控件绑定与校验。切图和视觉布局用 gen-unity-prefab。
---

# Unity C# 开发与 UGUI 页面脚本

## 任务分流

目标使用 unity_frame_demo 或同源 Frame 时，先读 [Frame 项目约定](references/frame-code.md)中涉及的条目。保留目标项目明确的覆盖配置。仅用户要求跨模块重构时参见 [game-refactor](../game-refactor/SKILL.md)。

先判断本次任务，只执行对应流程；混合任务分别处理涉及的部分。

| 任务 | 执行范围与验收 |
| --- | --- |
| 普通 C#、组件工具、生成器或代码排版（不涉及适配） | 读取项目规则、Editor 版本、目标脚本及相关程序集，执行下方通用规范和任务所需依赖检查。跳过预制体交接、UI 探测、页面注册、绑定生成/校验和页面交互验收。按变更验证编译、实际功能或格式化前后语义一致性 |
| 安全区组件、动态布局或尺寸约束代码 | 先读取依赖参考中的“适配代码任务与交接”，按实际需求实现和编译，再按共享适配规范验证涉及的手机/iPad 布局；不要求设计稿、重新制作页面、业务注册或无关绑定步骤 |
| UGUI 页面业务或字段绑定 | 执行下文 UI 流程。已有预制体可直接处理；存在 gen-unity-prefab 交付报告时才核对报告，不要求先运行该技能。先完成一页的编译、绑定、保存重载和交互检查，再处理其余页面 |
| 切图、布局、纹理导入或 Spine Alpha/材质配置 | 使用 gen-unity-prefab 的对应流程；本技能只处理其中的脚本业务部分 |

## 通用 C# 规范与依赖

创建或修改 C#、编写生成器时，先读取并执行 [C# 编码、排版与组件访问](references/csharp-conventions.md)，其中统一维护编码、换行、排版、组件复用、缺失 `GetOrAddComponent<T>()` 时自动补充及清理阶段的规则。

读取 [目标项目约定与依赖准备](references/project-and-dependencies.md)，普通任务先读“按任务检查依赖”，发现缺失再读[自动准备](references/project-and-dependencies.md#缺少依赖时自动准备)，页面与适配任务加读对应交接。仅准备本次功能需要的依赖并核对实际程序集可引用性。普通代码任务完成对应验证后直接交付变更、路径和验证结果。涉及适配的代码任务额外执行依赖参考中的适配交接，不因归类为普通 C# 而跳过相关布局验证。

## 常见问题规避（仅涉及对应代码时）

- 清理方法只销毁本页动态实例化的 Item。预先放在场景或预制体中的节点（例如 `rectSpecialItem`）不要加入动态对象清理列表，避免关闭前误删。
- 切换按钮可见性前，对序列化按钮引用判空，再调用 `button.gameObject.SetActive()`。
- Spine 优先使用预制体引用，确需动态加载时由项目资源层管理句柄。参考 [Frame 代码](references/frame-code.md) 和 [Spine 导入](../gen-unity-prefab/references/frame-layout.md)。

## UGUI 页面流程

1. 按[项目探测与绑定](references/ui-binding.md)核对实际预制体、View 和 Item 作用域，保留既有框架及手工字段。仅确认项目已使用随附版或本次需要安装该版时查[配置与基类约束](references/generator.md)，仅缺少且确需时安装。
2. 按[注册与业务验收](references/ui-verification.md)接入，ViewBase 注册约定只用于匹配的框架。执行负向检查、磁盘重载和真实入口交互，逐页交付证据。
