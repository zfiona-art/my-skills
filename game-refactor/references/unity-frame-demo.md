# unity_frame_demo 参考工程结构

本机参考目录为 `~/Documents/Miro/unity_frame_demo`。本页核对自 `dev` 分支提交 `65e523de`，Unity `2022.3.62f2`。优先使用用户指定的参考副本。可访问时复核当前提交、工作区差异和真实入口，版本不同时以实际代码为准。无法访问时注明采用本页快照。

规划时以此结构对照目标工程，按“现有路径 → 参考位置 → 沿用、适配或新增 → 验证入口”列出差异。用户指定按模板迁移时沿用以下分层与命名；普通审计保留目标工程已有等价实现。模板没有独立的 Scripts/Controller、Scripts/Service 或 View/PopUp 目录。页面层级与磁盘目录分开判断。

## 默认迁移规范

用户指定参考 `unity_frame_demo` 重构时，以下条款是目标工程的默认交付标准。用户明确覆盖的项目单独记录。下方目录树描述参考工程原貌，遇到差异按本节执行。普通审计、其他模板和回填公共模板不自动应用本节。

1. **完整导入框架**。先保存目标工程现有修改、依赖和回退点。完整复制模板 `Assets/Frame`、`Assets/Frame.meta` 和项目根 `.gitignore`，保留框架内部示例、插件和编辑器资源。按文件清单和哈希比对，列出 Spine 替换和项目兼容调整。向 `Packages/manifest.json` 合并模板中的 `com.coplaydev.unity-mcp` 与 `com.unity.ide.rider`，沿用模板兼容来源和版本，保留项目其他依赖。验证 Unity 解析、锁文件和编译。
2. **项目 Spine 优先**。复制前定位、备份项目原有 Spine，包括 Editor、Runtime、程序集、许可证和 .meta。比较版本、实际内容、定制补丁及 GUID。版本不同或同版本存在实现差异时，以项目完整库替换 `Assets/Frame/Scripts/Spine`，整目录替换，禁止两套混装。完全一致或项目没有原库时使用模板库。核对旧路径、包依赖、asmdef、材质与序列化引用，确保只加载一份。实测骨骼播放、事件、遮罩和复用。
3. **Main 对齐**。以 `Assets/Scenes/Main.unity` 为启动场景，保留 `AppEntrance`、`Main Camera`、`Directional Light`、`UI`。3D 游戏在 `Main` 场景根层级新增与 `UI` 平级的空节点 `Game`。3D 预制体和环境不得直接摆放在 `Main` 中。将环境封装成预制体，与其他 3D 预制体一起按类别存放在 `Assets/GameRes/Prefabs/` 下。运行时在资源包就绪后通过 YooAsset 动态加载，实例化到 `Game` 节点下。UI 使用 `Assets/Frame/Prefab/UI.prefab`，包含 Layer、Panel、PopUp 和唯一 EventSystem。业务 UI 和 3D 内容从预制体动态加载，场景不预摆业务实例。核对实际入口、相机、层级、冷启动和重复进出。
4. **资源分区**。遵循[资源分区与验收](migration.md#资源分区与验收)。禁止保留 GameRes/Original。业务音频包括直接引用的音频统一放 `Assets/GameRes/Audio/`。业务 `Assets/Resources` 仅放 `Loading/LoadingView.prefab` 和加载页必需资源。启动不依赖未初始化的包。仅运行时按地址加载的资源放 `Assets/GameRes`，直接引用的字体、贴图、材质、骨骼数据等放 `Assets/Arts`。除 Loading 外，业务预制体统一放 `GameRes/Prefabs`，按 UI、Item、Spine、3D 等职责分组。将 `GameRes/Spine` 中的预制体迁入 `GameRes/Prefabs/Spine`。动态贴图在 `GameRes/Textures` 下默认只分一层，如 Common、Game。保留 .meta，同步地址、索引、采集器、生成器和预热配置，检查重名、大小写、资源包及运行时加载。
5. **预制体和布局**。所有业务预制体根节点保存为启用，打开可预览，运行时由路由或对象池控制显隐。保留互斥状态和按业务隐藏的子节点。UI 在 `750×1624` 设计画布完成布局后，根 RectTransform 双轴全面拉伸，anchorMin=(0,0)、anchorMax=(1,1)，四边偏移归零，localScale=1。页面、弹窗、Loading、MsgTip 根节点仅挂一个同名业务脚本，文件名、类名、根名和预制体名一致。直接挂到宿主 Canvas，弹窗仅通过预制体锚点与宿主 CanvasScaler 适配，使用 Scale With Screen Size、MatchWidthOrHeight、Match=1（按高度）。核查 Main 实例覆盖值。禁止 DesignStage、ResponsiveCanvas、变相缩放容器和运行时弹窗尺寸适配脚本。全屏页背景铺满，只有顶部元素需要避让异形屏才挂 `SafeArea`，无顶部元素的全局界面不挂该节点，弹窗根下使用同级 `Mask` 和 `content`。按[布局约定](frame-layout.md)验证手机、平板、异形屏、点击、拖拽和动画坐标。
6. **统一提示和代码**。从模板导入 `GameRes/Prefabs/UI/MsgTip.prefab`、`Scripts/View/MsgTip.cs` 和依赖，注册 `ViewId.MsgTip` 与 `UI_MsgTip`。普通提示走 `UIManager.Instance.Tip(languageKey, ...)`，验证连续替换、自动消失和输入穿透。独立确认交互和有定位要求的玩法反馈保留专用表现。按[代码约定](frame-code.md)统一节点名、脚本、绑定及生命周期。
7. **字体与多语言**。业务字体统一替换为 `BALOO2-BOLD`，覆盖 Loading、场景、UI、Item、动态创建文本、字体资产和生成器。核查各目标语言字形、长文本及截断，缺字需明确记录并处理。实现 `Assets/GameRes/Config/LanguageConfig.json`，在 GameRes 就绪后通过 Frame LocalizationMgr 加载 `Config_LanguageConfig`。配置 LanguageKey、SourceText、各语言列、支持列表和回退语言。接入系统语言、设置切换、偏好持久化、静态绑定、动态格式化、缓存页重开刷新及加载页早期文案。按项目需求选择语言，验证缺键、切换、重启和存档兼容。

8. **Scripts 分类与命名**。重构及新建还原工程按[Scripts 目录分类与脚本命名](frame-code.md#scripts-目录分类与脚本命名)执行。按职责区分 View、View/Item、Effects、Graphics、Component、Resource，partial 随主类，移除仅标记移植来源的 Native 和 Original 前缀。Scripts/UI 按职责并入 View 等目录，落实[UI 预制体脚本与 Frame 复用](frame-code.md#ui-预制体脚本与-frame-复用)。迁移保留原 .meta、GUID 与预制体引用。下方模板快照未列出的职责目录按需创建。

9. **测试分区与正式包隔离**。项目自有测试代码按运行环境放入 `Assets/Tests/Runtime` 和 `Assets/Tests/Editor`，非代码测试资源独立放入 `Assets/Tests/Fixtures`。正式包不得包含测试代码或测试资源。按[测试归档与发布隔离](frame-code.md#tests-测试归档与发布隔离)分别验收。

## 参考工程目录快照

以下路径相对于项目根，省略第三方内部文件及示例业务明细。

```text
Assets/
├── Scenes/Main.unity
├── Frame/
│   ├── Prefab/UI.prefab
│   ├── Plugin/                         DOTween 等平台或插件依赖
│   └── Scripts/
│       ├── FrameWork/
│       │   ├── UI/                     UIManager，Model 下有 ViewBase、ViewContextData
│       │   ├── Message/                MessageManager、MessageBehaviour
│       │   └── Localization/           同级还有 Sound、Platform、Network、Local、Util 等
│       └── YooAsset/                   同级还有 UniTask、Spine、UiParticle 等
├── Scripts/
│   ├── AppEntrance.cs                  启动和初始化编排
│   ├── Game/                           GameEvent、GameEventData、SafeAreaAdapter
│   ├── Manager/                        ModelMgr、ViewRouter、ConfigManager、ObjectPoolMgr、DataHander
│   ├── Model/                          业务模型
│   │   ├── Config/                     配置数据类型
│   │   └── View/                       ViewId.cs、ViewPath.cs、ViewContexts.cs
│   ├── Resource/                       GameAssets.cs、GameAssets.Config.cs、GameAssets.Items.cs
│   ├── View/                           页面、弹窗与 MsgTip 脚本
│   │   └── Item/                       可复用子项脚本
│   └── Network/Login/                  示例登录适配
├── Resources/
│   ├── Loading/                        LoadingView.prefab 和首屏依赖
│   └── Font/                           同级根目录有 YooAssetSettings.asset、DOTweenSettings.asset
├── GameRes/
│   ├── Config/                         LanguageConfig.json、PoolConfig.json 和业务配置
│   ├── Prefabs/
│   │   ├── UI/                         MainView、SettingView、NetErrView、MsgTip
│   │   └── Item/                       例 MineDigrItem.prefab
│   ├── Textures/                       Common、Game
│   ├── Sounds/                         参考目录，目标工程统一迁入 GameRes/Audio
│   └── Spine/                           按地址加载
├── Arts/                               Icons、Shader、Spine 等直接引用资源
├── Editor/
│   ├── UIBindCodeGenerator/            生成、绑定、清理和 PrefabBindingAudit
│   ├── GamePackageBuilder.cs
│   ├── AssetBundleEncryption.cs
│   └── TextureImportSettings.cs
├── AssetBundleCollectorSetting.asset
├── Plugins/
└── StreamingAssets/
Packages/manifest.json
ProjectSettings/EditorBuildSettings.asset
```

## 真实入口与调用链

1. **启动**。Build Settings 启用 `Assets/Scenes/Main.unity`，场景有 AppEntrance，引用 `Assets/Frame/Prefab/UI.prefab`。宿主 UI 下有 Layer、Panel、PopUp 和 EventSystem。按 [布局约定](frame-layout.md) 核对排序、安全区和输入。
2. **初始化顺序**。`AppEntrance.Init` 先创建模型，初始化 YooAssets、声音与 UIManager，设置 `UIManager.Instance.ReleaseChildren = GameAssets.ReleaseItems` 并挂载 ViewRouter。`LoadingStart` 先显示 Resources 加载页，再创建或取得 GameRes 默认包，编辑器走 EditorSimulateMode，Player 走 OfflinePlayMode。之后初始化语言、配置与对象池，执行示例离线收益检查、任务初始化和登录。完成后 `ViewRouter.ShowMain` 等待主页面加载成功再关闭 Loading。区分 YooAssets 全局初始化与资源包初始化。
3. **页面**。以设置页为例，从 `GameEvent.OpenSettings` 追到 `Manager/ViewRouter.cs` 和 UIManager。检查 `Model/View` 的 ID、地址和上下文，配对 `View/SettingView.cs` 与 `GameRes/Prefabs/UI/SettingView.prefab`。复用 Frame 的 ViewBase 和 MessageBehaviour，缓存页每次显示时重设参数。业务状态经 ModelMgr 访问。具体生命周期见 [代码约定](frame-code.md)。
4. **资源**。核对采集文件中的包名 GameRes、采集根 Assets/GameRes 和规则 AddressByFolderAndFileName。加载页使用 Resources 地址 `Loading/LoadingView`，普通页使用 `UI_MainView` 等地址，配置示例为 `Config_PoolConfig`。重复子项按 `Item_类名` 加载，新增时同时核对脚本名、Prefab 名、PoolConfig 和 GameAssets.Items 的预热及释放。移动文件前先检查拼接地址、直接引用和 .meta。
5. **验证**。页面走一次生成、绑定、保存、重载和重生成。资源迁移用模板菜单 `Frame/Build GameRes` 核查真实包及加解密，再验证 Player 的冷启动、错误覆盖、重试、切页和子项回收。记录编辑器模拟与实际包结果。

## 复用边界

保留目标玩法、存档、SDK 与在线或离线行为。分辨率、资源分区和框架导入按本页默认迁移规范执行。挖矿、奖励、登录服务及地址是示例业务，不随目录迁移自动复制。已存在同名插件时先核对版本、程序集及 GUID。仅做计划时不生成目录、不启动 Unity、不执行构建。
