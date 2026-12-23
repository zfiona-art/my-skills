# Frame 脚本约定

1. 检查目标 Frame、程序集和生命周期。直接继承现有 ViewBase。生成器 PageBaseTypeName 按实际完整名配置，如 FrameWork.UI.ViewBase。沿用现有命名空间，不新增命名空间。手写与生成区都使用 using 和短类型名，冲突用 using 别名，避免 global::。C# 写入 UTF-8 BOM，保留换行。
2. 通过 Frame MessageManager 发业务事件。检查已有消息基类。只有目标已使用相同 FrameWork.Message API 且缺失等价实现时才引入 [MessageBehaviour](../assets/Runtime/MessageBehaviour.cs)。Events 声明监听，Receive 分派，启停成对注册解绑。重写启停方法时调用基类。已有 ViewBase 生命周期直接复用。
3. 业务流程通过 ModelMgr.Instance 获取模型。规则、数据修改、持久化和变更通知归模型。View 和 Item 消费展示数据、发送操作，不保存控制器、会话或引擎引用。高频刷新携带稳定 ID 和变更范围，只更新变化项，首次打开和重建走全量。
4. ViewRouter 集中引用 ViewId、ViewPath、ViewContextData 和 UIManager。使用原有异步加载和 CloseView，避免同步旁路或 GetViewComp 后 Configure。全屏切换按产品要求处理互斥，启动失败弹窗允许覆盖 Loading。缓存页每次 OnShowView 重设参数，隐藏清理监听、回调、计时和异步结果。弹窗使用 ViewBase Scale，提示走 MsgTip。
5. GameAssets 管理配置、图片、字体、材质、音频、Item 与动态 Spine 的地址和句柄。ObjectPoolMgr 只管理实例。按配置预热并限制闲置数，归还时清理嵌套租借项、动画、监听和旧数据。异步回调核对租借代次，失效即释放。不要回收静态节点。LanguageConfig 在加载时匹配静态文本，动态格式化内容由刷新逻辑负责。
6. SkeletonGraphic 自动播放，关键帧和结束用 Event、Complete 并解绑。保留动态位移，避免 TrackTime、逐帧骨骼采样、OverrideTexture、临时 RenderTexture 或事件触发额外缩放补间。动态切换 SkeletonDataAsset 时走 GameAssets 并重新初始化。
7. 同一组件复杂时可用 partial 共用状态和绑定。独立生命周期或真实复用才拆组件，不为转发一层新增管理器。核对生成区之外的使用点，检查部分类型、动画、路径与 UnityEvent 后清理无用前缀。生成、编译、绑定、保存、重载、再次生成，验证无二次变化。实测重复开关、切换语言和回收复用。
