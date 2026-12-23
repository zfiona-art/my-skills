# 迁移顺序与验收

参考 unity_frame_demo 时按[默认迁移规范](unity-frame-demo.md#默认迁移规范)执行表中模板项。其他任务按依赖选择阶段，已有同等能力时沿用。优先消除重复所有权和实际故障。每阶段记录修改前基线和复现步骤，失败时只撤回本轮自己的变更，保留原有工作区编辑。需要隔离验证时同步目标版本、实际采集和平台设置。

| 阶段 | 处理范围 | 验证 |
| --- | --- | --- |
| 1 框架 | 递归盘点 Scripts，检查命名空间、.asmref、Original 前缀和重复管理器。按职责将 Scripts/UI 并入 View 等目录，核对 View、View/Item、Effects、Graphics、Component、Resource，登记脚本路径、类型、GUID 与引用基线。盘点测试资源与生产依赖，登记原路径、GUID、哈希和加载键。查找散落的测试代码并按职责迁入 Assets/Tests/Runtime 或 Assets/Tests/Editor。比对 Frame、消息基类、单例、工具类、包版本与 asmdef。模板迁移完整复制 Frame、Frame.meta 和 .gitignore，差异 Spine 用项目库替换，manifest 合并 Unity MCP 和 Rider。其他重构按需移植。 | 编译，无重复类型、丢失脚本和新循环依赖 |
| 2 启动 | 模板 Main 保留 AppEntrance、Main Camera、Directional Light、UI，业务 UI 动态加载。3D 游戏在 `Main` 场景根层级新增与 `UI` 平级的空节点 `Game`。3D 预制体和环境不得直接摆放在 `Main` 中。将环境封装成预制体，与其他 3D 预制体一起按类别存放在 `Assets/GameRes/Prefabs/` 下。运行时在资源包就绪后通过 YooAsset 动态加载，实例化到 `Game` 节点下。保留登录、重试、更新及原有在线或离线模式。AppEntrance 先从 Resources 显示 Loading，再初始化包、配置、语言、模型与预热。 | 冷启动、资源缺失、失败重试及重复初始化。3D 游戏核对 Main 保存时 Game 为空、无预摆环境，运行时实例挂在 Game 下，重复进入无残留 |
| 3 资源 | 执行[资源分区与验收](#资源分区与验收)，清零 GameRes/Original，音频归 GameRes/Audio。非代码测试资源统一迁入 Assets/Tests/Fixtures，保留 .meta 和测试引用，QA 按需单独加载，排除正式收集及间接引用。通过 GameAssets 管理动态地址、预加载、使用者、失败清理和释放。保留现有采集、加解密、分包与补丁规则。 | 验证 Editor 与 QA 读取，模拟加载和实际构建包分别验证，检查大小写、重入和释放 |
| 4 UI | 模板按 750×1624 核对宿主 Canvas、Mask/content、EventSystem，按顶部避让需求逐页检查 SafeArea，无顶部元素的全局界面不挂该节点，导入 MsgTip 并统一普通提示。执行[UI 预制体脚本与 Frame 复用](frame-code.md#ui-预制体脚本与-frame-复用)。ViewRouter 直接调用 UIManager，统一异步加载、缓存与互斥，消除并行页面管理。 | 在当前 Unity 编辑器以 750×1624 执行[全量 UI 适配与逐页截图验收](editor-acceptance.md#全量-ui-适配与逐页截图验收)。检查提示替换、消失、输入穿透、连点、加载中关闭、重开参数、遮罩、返回路径和多比例屏幕 |
| 5 消息 | 业务事件与界面路由分离，路由创建 ViewContextData。复用消息基类，成对订阅和注销。移除只转发调用的中间层。 | 跟踪输入到业务和刷新链，反复开关后每次只触发一次 |
| 6 数据 | 业务通过 ModelMgr.Instance 取得模型。将状态修改、规则与存档收拢，保留旧数据兼容。视图消费展示接口。 | 用存档副本验证读写、失败、重启恢复及奖励幂等 |
| 7 预制体 | 按职责归类脚本，partial 随主类，去掉仅表示移植来源的 Native 和 Original 前缀，移动时保留原 .meta 并同步生成器。模板业务预制体根节点默认启用，除 Loading 外统一归 GameRes/Prefabs，含 Prefabs/Spine。页面根全面拉伸、零偏移，仅挂一个同名业务脚本，直接继承 ViewBase。静态组件由所属页面唯一绑定，禁止重复持有或运行时补绑。弹窗用预制体锚点与宿主 CanvasScaler（MatchWidthOrHeight、Match=1）适配，禁用 DesignStage 和 ResponsiveCanvas。统一页面、节点、脚本和字段命名。静态布局归预制体。重复子项提取 Item，按配置加载。生成绑定前核对 partial、路径、动画和 UnityEvent。 | 编译、生成、绑定、保存、重载，执行 PrefabBindingAudit，再生成检查幂等，验证旧路径和重复字段不再生成 |
| 8 高频刷新 | 按稳定 ID 增量刷新，保留全量重建。GameAssets 持有模板句柄，ObjectPoolMgr 管租借与容量。 | 对比增量与全量，反复租还、跨页、异步晚到、空闲上限和内存 |
| 9 表现 | 静态 Spine 直接绑定，动态资源按需加载。SkeletonGraphic 驱动，事件和完成回调配对。保留动态位移和 UGUI 文案。 | 真正播放、打断、复用、遮罩、透明边缘与回调次数 |
| 10 本地化 | 模板字体统一 BALOO2-BOLD，实现 LanguageConfig.json 多语言配置及持久化，加载时绑定静态文案，动态数值按业务刷新。按目标字体覆盖范围验证。 | 字形、切换语言、重启保留、缺键回退、长文本、隐藏缓存页重开 |
| 11 收尾 | 合并无独立职责的包装层。检查引用、包和构建产物，重跑只读审计。 | 必须在目标工程当前 Unity 编辑器中从磁盘重新加载 Main 场景并进入 Play Mode 验收，按[当前编辑器验收](editor-acceptance.md#当前编辑器验收)记录结果。核对全量 UI 清单、逐页截图及点击证据，未覆盖项不得计为通过。对照新旧脚本路径、类型、GUID、预制体引用和动态挂载，核对 Tests 外残留、测试发现和执行，分别验证正式包测试代码与测试资源均为零，检查差异、场景入口、主流程与可选打包，列出未验证项 |

## 资源分区与验收

第 3 阶段按使用方逐项盘点，第 11 阶段在重新导入或生成后复查。禁止保留、创建或通过复制、链接、生成器恢复 `Assets/GameRes/Original`，空目录、大小写变体和残留目录 .meta 同样不合格。只读审计报告差异，执行迁移时先查加载、依赖和重建用途，禁止按目录名直接删除。

| 使用方式 | 目标与要求 |
|---|---|
| 业务音乐、音效、语音 | 统一放 `Assets/GameRes/Audio/`，按用途分组。包括预制体、场景、Timeline 直接引用的音频。禁止散放于 Arts 或另建 Sounds。沿用 GameRes 根收集范围时移除重复的音频收集器。 |
| 运行时配置 | 放 `Assets/GameRes/Config/`，按需分 Levels、Rules、UI、Presentation、World 等。按读取证据区分运行时绑定表、关卡和规则与纯导出数据。 |
| 运行时表现 | 业务预制体按职责归 GameRes/Prefabs，动态贴图归 GameRes/Textures 浅分组。直接依赖的模型、材质、动画、Timeline、光照、字体和骨骼等归 Arts。需独立寻址的美术资源核实收集范围与地址，禁止整库重复收集。Resources 保留 Loading 及必要启动依赖。 |
| 仅供重建或对照 | 原始层级、粒子及 Timeline 导出、导入报告、源网格和映射表等放工程根 `SourceData/`，可按来源细分。用编辑器文件读取或路径表解析。不得直接或间接进入 Player、StreamingAssets、YooAsset 内置包或远端包。测试专用输入按 Tests/Fixtures 规范处理。 |

1. 核对脚本、配置、动态拼接、场景和预制体依赖、导入器及外部工具。双用途文件保留一份可运行的产物供编辑器复用，必要时从外部源生成精简运行数据。来源不明的文件登记为待核实，不得判为清理完成。
2. 保留资源 .meta、GUID 和必要的 fileID。同步 YooAsset 地址规则与收集器、资源管理器、别名、预热、脚本、生成器、测试夹具和文档。兼容逻辑键须映射到新路径。验证重建输入可读、产物路径正确且无旧目录回写。
3. 运行只读审计并复核活动路径和包清单。逐项验证迁移后的独立地址加载、对象身份与释放，检查直接依赖无丢失、无重复收集。重新加载 Main，在当前编辑器 Play Mode 验证主流程、背景音乐循环、交互音效和静音设置。区分音源状态和实际输出。Editor 模拟加载、正式构建与真机结果分列，未执行项写明未验证。

## 资源与模板同步

用 Unity AssetDatabase 移动或同步移动 .meta，保留原 GUID 和必要的 fileID。交叉检查场景、嵌套预制体、图集、材质、配置、生成器、Resources、拼接地址、YooAsset 收集结果、StreamingAssets 和平台覆盖。Arts 可作为直接引用依赖进入包，目录名不能证明资源无用。仅在授权清理且证明无引用后移除。保留许可与归属信息。

回填公共模板时，按文件清单逐项对比，保留模板示例、服务入口、原有导入器和地址规则。排除来源游戏的规则、关卡、货币、广告位、图片、业务事件、测试场景、构建产物和凭据。验证新文件的 .meta、程序集、link.xml、包内资源与目标版本兼容性。不要把某一竖屏项目的分辨率、字体或命名强加给全部项目。
