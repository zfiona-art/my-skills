# Miro 游戏开发技能

在 Codex 中打开目标工程，输入 `$技能名` 并说明文件路径、修改范围和验收目标。点击下表中的名称可查看示例。

| 技能 | 适用任务 |
| --- | --- |
| [cocos-to-unity](cocos-to-unity/README.md) | 迁移 Cocos Creator 预制体和 TS/JS 逻辑 |
| [psd-ui-reskin](psd-ui-reskin/README.md) | 重绘分层 PSD，保留文字和控件状态 |
| [gen-unity-prefab](gen-unity-prefab/README.md) | 制作 UGUI 预制体、切图或配置纹理导入 |
| [gen-unity-script](gen-unity-script/README.md) | 编写 C#、实现交互、绑定页面控件 |
| [game-refactor](game-refactor/README.md) | 审计已有 Unity 工程，分阶段重构并回归 |
| [game-reverse](game-reverse/README.md) | 分析游戏素材，分批还原并对比验收 |
| [unity-sdk-integration](unity-sdk-integration/README.md) | 接入、升级、移除 SDK 或核查成品包 |

## 如何组合使用

例如，要把商店设计稿做成可交互页面，可先用 `$gen-unity-prefab` 完成布局和多分辨率检查，再把预制体路径、商品数据接口及点击规则交给 `$gen-unity-script`。已有预制体时可直接从绑定开始。

## 目录与同步

每个子目录都是独立技能，入口为 `SKILL.md`。部分技能通过相对路径共享规范，安装时请保留同级目录结构。当前全局副本位于 `~/.codex/skills/miro/`。仓库与全局目录各自保存文件，后续修改需再同步。
