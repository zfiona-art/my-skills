## ViewBase 页面注册与传参

仅对实际采用 `UIManager` / `ViewBase` / `ViewId` / `ViewPath` 的项目使用以下约定，其他框架沿用现有 API。详细代码见 [View 页面模式](view-pattern.md)。

1. 在 `Assets/Scripts/View/` 创建继承 `ViewBase` 的页面脚本。
2. 在 `Assets/Scripts/Model/View/ViewId.cs` 添加 `public const string` 页面 ID。
3. 在 `Assets/Scripts/Model/View/ViewPath.cs` 用下一个可用数字 ID 与预制体名（例如 `UI_MyView`）注册路径，实际 API 和路径以项目为准。
4. 在路由层按界面类型调用 LoadLayer、LoadPanel、LoadPopUp 和 CloseView。View 与 Item 发业务事件。

路由层构造 ViewContextData，优先使用具名子类。页面每次在 OnShowView 调用基类后读取并校验参数，缺参时清除旧状态。

## 业务接入与验证

- 对照实际代码用途检查前缀，确认无引用节点未使用映射前缀、重复生成后没有多余字段，且需要的引用仍然有效。绑定校验器检查字段与组件的对应关系，代码是否使用该字段需单独核对。

- 沿用项目的页面注册、资源加载、参数对象、显示/隐藏生命周期和事件解绑。参考现有可工作的同类页面接入，不能把继承 ViewBase 当成已完成接入。
- 用户要求的按钮、动态值、列表刷新和状态切换接到项目真实模型/服务；未提供的业务行为或不可访问服务明确记录。预览数据、模拟广告或本地提现状态不能记作真实服务验收。
- 项目没有合适的绑定检查且随附规则适用时，自动将 [PrefabBindingAudit.cs](../scripts/PrefabBindingAudit.cs) 放入适当 Editor 目录，选择 prefab 或目录执行 Assets/Prefab UI/Audit Prefab Bindings。随附校验器从已加载程序集发现唯一 UIBindCodeGenerator，读取静态 IDictionary<string, Type> PrefixComponentMap，检查同名页面、Item 作用域和直接单值组件引用。DLL 内生成器可被发现；多生成器或不同接口需用项目工具/适配检查，不删除项目代码来消歧。
- 使用项目现有绑定方式执行负向和重复操作检查，手工流程重复绑定、保存和重载验证幂等，不为测试安装另一套工具。有生成器时必须实测重复生成。负向检查至少覆盖同作用域重名在写入前拒绝、真正漏绑仍能报告、手工可选资源不误报；再验证新增/删除控件及重复生成（纯手工时重复保存重载）不改变业务区域、脚本 GUID 和命名空间。
- 校验通过后从真实入口打开页面，验证必要交互、关闭重开、数据刷新与事件回调次数。动态文本、列表或脚本显隐改变布局时，按[适配交接](project-and-dependencies.md#适配代码任务与交接)回归相关页面；不重复制定验收矩阵。记录当前项目实际 Editor/包版本、依赖准备结果、编译、保存重载和交互结果；区分编译检查、Editor 测试、模拟服务与真实设备/业务验证，不要求为本任务额外验证其他版本。
- 交付脚本及路径、绑定/Item 变更、框架接入点和验证结果。切图、九宫格和视觉布局任务交给 gen-unity-prefab；已有预制体可直接使用本技能，无需重新制作 UI。
