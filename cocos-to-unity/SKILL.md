---
name: cocos-to-unity
description: 将 Cocos Creator JSON 预制体或 TypeScript/JavaScript（TS/JS）脚本单独或联合迁移至 Unity UGUI 和 C#，支持批量转换及资源映射。
---

# Cocos 到 Unity 迁移

## 项目预检与共同约束

- 读取源项目 Cocos 版本、样例数据和目标项目 AGENTS.md、Unity 版本、UGUI 组件、程序集、目录、已有页面/Item、资源加载与事件接口。检查已有改动；保护已有 GUID、节点名、层级顺序、序列化引用和业务代码；工具更新已有输出的边界见执行契约，不覆盖无关资产。

- 新建和修改 C# 使用 UTF-8 BOM，保留已有 LF/CRLF；生成器显式使用带 BOM 的编码。需要详细 C# 排版与组件访问约定时读取 [C# 规范](../gen-unity-script/references/csharp-conventions.md)。

## 按输入选择流程

- 预制体先读[转换预检与验收](references/conversion.md)，再按[预制体流程](references/prefab-migration.md)和[组件映射](references/component-mapping.md)运行转换器并实测导入。
- TS/JS 先按目标工程填写[配置示例](assets/project-mapping.example.json)，核对[项目配置](references/project-mapping.md#项目配置)中的 script_conventions，联合转换通过 `--config` 传入同一配置，按[脚本迁移模式](references/script-migration.md)手工迁移生命周期、事件、模型、存储与动画，没有自动全量转换器。
- 联合任务执行两条路径。先定目标框架、资源映射和页面契约，完成一个预制体与脚本的转换、编译、绑定和实际入口验证再批量处理。

只迁移预制体时不自动生成未要求的业务脚本；只迁移脚本时不要求重新转换预制体。不要把 JSON 预制体误按 Unity YAML 输入转换，也不要把 Cocos Creator 不同版本的数据结构当成相同格式。

`MessageManager`、`CustomPrefesUtil`、YooAsset、UniTask、DOTween、`OnViewAwake/OnViewDestroy/CloseView` 和 ViewContextData 是脚本参考中的来源项目模式，适用边界和具体迁移规则集中在该参考维护。目标项目的等价 API 优先，不自动引入另一套框架。

脚本分支验证编译、事件解绑、参数、数据持久化、Tween 与生命周期的实际行为；联合迁移还需验证脚本组件与控件绑定、页面打开/关闭重开及动态数据。只检查任务涉及的部分。交付文件路径、源到目标映射、调整过的默认约定和验证证据；明确未支持的源组件、未接入业务以及尚未验证的设备/场景。
