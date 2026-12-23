## 资源目录与重建数据隔离

禁止保留或重新生成 `Assets/GameRes/Original`，包括空目录和残留目录 .meta。游戏音乐、音效和语音统一放 `Assets/GameRes/Audio/`，禁止放入 `Assets/Arts/Audio/`。运行时配置归 `GameRes/Config`，仅供编辑器重建的源数据移到工程根目录 `SourceData/`，排除正式包。按[资源分区与验收](migration.md#资源分区与验收)逐项追踪引用、同步加载地址及生成器，并复查重建后的目录和运行表现。

## 3D 游戏场景规范

3D 游戏在 `Main` 场景根层级新增与 `UI` 平级的空节点 `Game`。3D 预制体和环境不得直接摆放在 `Main` 中。将环境封装成预制体，与其他 3D 预制体一起按类别存放在 `Assets/GameRes/Prefabs/` 下。运行时在资源包就绪后通过 YooAsset 动态加载，实例化到 `Game` 节点下。详见[布局与验收](frame-layout.md#3d-游戏场景)。

## Scripts 与 Tests 默认规范

项目自有测试代码按运行环境放入 `Assets/Tests/Runtime` 和 `Assets/Tests/Editor`，非代码测试资源独立放入 `Assets/Tests/Fixtures`。正式包不得包含测试代码或测试资源。重构时盘点已有文件，还原时从首次创建测试内容起执行[测试归档与发布隔离](frame-code.md#tests-测试归档与发布隔离)。

重构及还原默认执行[Scripts 目录分类与脚本命名](frame-code.md#scripts-目录分类与脚本命名)。计划列出职责与目标路径，执行时保留原 .meta 和预制体引用，交付时核对命名、GUID、绑定和运行表现。只读分析只报告差异。

完整重构须逐文件盘点 `Assets/Scripts`，将 `Scripts/UI` 中的页面和弹窗并入 `Scripts/View`，其他脚本按职责归类。自有业务脚本默认不用命名空间、不加 `.asmref`、不用 `Original` 来源前缀。迁移已有类型前核实程序集、序列化和外部契约。

Frame 项目必须执行[UI 预制体脚本与 Frame 复用](frame-code.md#ui-预制体脚本与-frame-复用)。每个独立页面或弹窗由根节点唯一同名业务脚本直接继承 `ViewBase`，持有本页序列化组件引用。直接复用 `UIManager`，消除重复页面管理、组件绑定和事件监听。同步预制体、调用方、生成器及测试，验证重建幂等、加载中关闭、重开和清理。
