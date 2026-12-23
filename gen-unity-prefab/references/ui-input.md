## UGUI 制作的边界与项目探测

- 读取目标项目的 AGENTS.md、ProjectSettings/ProjectVersion.txt、Packages/manifest.json（存在时）、现有 UI 预制体及其 .meta。记录 Editor 版本、UGUI/TMP 可用类型、字体/材质、Canvas 渲染模式、CanvasScaler、安全区方案、资源与图集目录、加载地址和命名约定。连接多个 Editor 时先选择目标实例。
- 预制体制作只处理 UGUI。UI Toolkit、NGUI、FairyGUI 项目先查是否有可独立使用的 UGUI 区域；没有则说明技术栈不适配，不替换现有 UI 系统。
- 沿用项目的 Text 或 TMP_Text/TMP_InputField 及字体资产，不为方便切换文本体系或自动升级包。混用时逐控件跟随已有用途。缺少本次必需依赖时按下方流程自动准备兼容版本，不替换项目已有包版本。
- 生成前读取 [结构和命名规范](structure-and-naming.md)。按用户要求、项目既有规则、随附默认规范的顺序确定层级、节点与图片命名。新增内容落实选定规则；保留既有业务节点名和引用，不靠批量改名统一风格。
- 不新建业务 C#，不引入 ViewBase，不生成字段或执行代码绑定，不改业务注册和资源加载入口。适配所需的 SafeAreaAdapter 是允许的运行时基础组件：优先复用项目实现，缺少时按 [分辨率与安全区规范](resolution-and-safe-area.md) 复用 gen-unity-script 的简单适配器。UGUI 原生组件内部引用属于预制体配置，可以设置。保留已有页面脚本及其引用；需要新增代码能力时交给 gen-unity-script，纯预制体任务可独立完成。
- 可用目标 Editor 已支持的操作或一次性 Editor 辅助脚本构建资产；辅助脚本仅做资源/布局/截图操作，不成为运行时依赖。临时 C# 使用 UTF-8 BOM，放 Editor 目录并在验收后移除；重载确认预制体不依赖它。

## UGUI 制作的输入与依赖预检

支持 PSD、蓝湖、Figma 和已授权导出的高清图。先识别输入，再读 [来源与依赖准备](sources-and-dependencies.md) 的对应流程；不要同时要求用户安装三个设计平台。

1. 检查本次需要的工具、模块、目标 Editor/UGUI、字体与设计访问能力。可用依赖直接复用；缺失的必需依赖自动下载并安装兼容版本，再实际验证，不只输出安装建议。
2. Python 图像依赖使用 [bootstrap_dependencies.py](../scripts/bootstrap_dependencies.py)：默认自动检测并在任务 work 目录隔离安装 Pillow；PSD 输入增加 psd-tools。--check 仅检查。后续使用返回的 Python 执行裁切和叠加，不修改系统 Python。
3. 蓝湖/Figma 工具或连接缺失时先发现可用插件及安装入口；宿主允许自动安装则执行，只有插件建议入口时发起连接建议。OAuth、账号授权、许可或系统审批由用户完成，不能声称已自动登录或绕过授权。继续不依赖该连接的工作。
4. 目标 Unity 的必需官方包缺失时，通过该 Editor 的 Package Manager 获取兼容包，保留已用版本、锁文件与现有字体/材质；缺少可选自动化工具时优先用已可用的 Editor 路径。不自动引入业务框架或绑定工具。
5. 记录实际依赖版本、来源、安装结果、设计访问状态和剩余限制。当前只更新 skill 时不安装所有设计平台；以上自动准备在实际输入任务中按需执行。

## Unity 版本与工具选择

流程以实际能力检测为准，不承诺任意 Unity 版本直接运行，也不升级项目来迁就工具。

- Unity 2018.3+ 优先用 LoadPrefabContents / SaveAsPrefabAsset / UnloadPrefabContents；在 finally 释放加载内容。修改变体和嵌套预制体时保留继承关系，明确编辑源或变体覆盖。不要拆包或重建整个旧页面来规避编辑问题。
- 更早版本只使用目标 Editor 提供的 PrefabUtility API，先在副本验证保存和重载；无法可靠编辑时保留素材与布局成果并说明限制。不要把新版 YAML 或 .meta 硬套到旧版。
- 2021/2022 LTS 与 Unity 6 仍逐项探测 Sprite 导入、TMP、字体、图集、截图和保存能力。SRP、自定义材质、World Space/Camera Canvas 按项目实拍验证，不能仅凭版本号判断兼容。
- Unity MCP 是可选执行入口；不兼容或未连接时可用目标 Editor 的菜单、临时 Editor 脚本或手动流程，不把 MCP 可用性当成预制体兼容性。
- 蓝湖通过可用工具取得页面/状态、无标注原稿和区域数据；PSD 逐画板/图层读取；Figma 通过授权工具取得 file/node、frame、组件状态和导出图。详细流程见 [来源与依赖准备](sources-and-dependencies.md)。已有高清导出图可直接登记后裁切。
- AI 补绘仅在无法获得完整素材时使用可用的 imagegen / gpt-image-2；叠加对照使用 scripts/overlay.py（Python 3 + Pillow），或图像编辑器的 50% 图层。

## 取原稿与拆页面

1. 用蓝湖项目链接调用 `lanhu_get_designs` 建立页面和状态清单，再用 `design_id` 调用 `lanhu_get_design_overview`。记录版本或快照 ID、原稿画布尺寸及图像像素尺寸。本地 PSD 逐画板登记页面、图层、可见状态和画板原点。Figma 从链接定位 file key / node-id，读取 frame、组件/实例、variant、Auto Layout 和 constraints，并记录可用版本或修改时间、原稿与独立素材导出结果。单独记录原稿的导出倍率，后续尺寸以项目设计画板的 1× 像素为准。
2. 蓝湖输入用 `lanhu_inspect_design_region` 指定快照和源画布矩形或节点 ID，核对层级、文字样式、遮挡和透明边缘。用无标注的清晰图裁切，带标注图只用于定位。按返回比例把画布坐标换算到图像像素。缩略图和整页带标注截图不作为成品。
3. 为每页列出常态、弹层、隐藏节点和触发条件。区分页面底图、可伸缩面板、独立图标、可交互控件与动态文本。先在其他页面或状态找同款完整素材，尤其是按钮底、箭头、广告标和提示底板。
