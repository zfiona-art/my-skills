# Frame 预制体交付

- 先核对场景和嵌套预制体覆盖。Main 下 UI 的 Layer、Panel、PopUp 分别使用自己的 Canvas 和排序，EventSystem 在 UI 下且全场景只启用一个。复用宿主 CanvasScaler。竖屏模板默认 Scale With Screen Size、750×1624、Match Width Or Height、Match=1。避免额外缩放根或用运行时代码重写静态位置。
- 全屏 Layer 的背景铺满，交互区放 SafeArea，不包弹窗 content，不套弹窗动画。随附 SafeAreaAdapter 处理顶部，保留 upOffset，底部和左右按实际设备验证。Panel 承载二级界面。PopUp 保留遮罩和 content，配合 ViewBase 的 Scale，不叠加另一套入场动画。提示复用 MsgTip，确认对话框仍需独立交互。保留已有脚本和动画依赖的节点。
- GameRes/Prefabs/UI 放界面，GameRes/Prefabs/Item 放重复子项。列表、重复开关、货架选项和特效使用独立 Item，布局容器留在页面。只给代码直接引用的节点添加 PrefixComponentMap 前缀，字段与节点同名，go 绑定节点自身。明确每个 Item 的绑定边界，纯装饰用语义名。
- 启动期依赖必须在包初始化之前可用。Loading 与需要独立 Resources 加载的依赖放 Resources，保留可直接引用的 Arts 依赖。动态地址资源进 GameRes，避免重复打包。移动带 .meta，核对采集规则和大小写。
- Spine 默认随预制体挂 SkeletonGraphic 和 SkeletonDataAsset，静态资源放 Arts/Spine，确需按地址加载的资产放 GameRes/Spine。新资源尽量同目录同名同前缀、单 atlas 页，既有多页资源需重新打图集后再调整。核对 atlas 引用、PMA 或直通 Alpha、材质、混合模式、遮罩与边缘。文字和动态内容保留 UGUI，位移交脚本。
- 重载预制体，实测长屏、窄屏和平板的安全区与点按。将绑定清单、动态容器和本地化键交给 gen-unity-script。纯预制体任务不新增业务逻辑。
