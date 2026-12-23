## 阶段 0 · 先分析来源，再建立工程

用用户的语言交付。先识别输入和任务范围。给出游戏包或链接要求还原时，默认先读[逆向与分批还原规程](reconstruction.md)，调用 $reverse-engineer-anything 用 REA 取得原版证据，再按 $game-refactor 的现行规范，参考 `unity_frame_demo` 新建 Unity 工程并实际还原。阶段 0B 建工程前先读[工程规范](../../game-refactor/SKILL.md)和[默认迁移规范](../../game-refactor/references/unity-frame-demo.md#默认迁移规范)，从首批实现到最终验收持续执行，无需另行要求重构。按[阶段表](stages.tsv)将以下范围确认、基线、玩法识别、清单、动态验收、修复、回归和交付贯穿开发。每批边实现边验收，最后汇总全量结果。还原任务包含范围内的差异修复与复测。

Unity 项目从首批起执行[测试归档与发布隔离](../../game-refactor/references/frame-code.md#tests-测试归档与发布隔离)。项目自有测试代码按运行环境放入 `Assets/Tests/Runtime` 和 `Assets/Tests/Editor`，非代码测试资源独立放入 `Assets/Tests/Fixtures`。正式包不得包含测试代码或测试资源。工程质量和构建检查按专项 17 执行，代码与资源分开验收。新建工程的模板符合性与原版还原度分别验收。仅对已有工程进行架构迁移时才需用户明确要求。
