# 平台流程与验收

只执行通用步骤与当前目标平台对应的章节。

## Unity 入口与导出

1. 查 ProjectVersion、Packages/manifest.json 和 packages-lock.json、嵌入包、Assets/Plugins 平台导入设置、asmdef、宏、场景入口、持久单例、重复监听及编辑器假实现。核对 UPM、unitypackage、原生 SDK 和适配器各自版本。检查运行时代码是否被条件编译排除。权限、应用身份和同意状态要跨原生桥与 Unity 保持一致。
2. 从打包菜单、CI、BuildPipeline、EDM4U 到导出后处理追踪配置所有者。先备份本地原生自有文件，使用隔离副本和空目录测试。复现项目原有目标平台、资源构建、IL2CPP、压缩、签名类型和混淆流程。若需要 YooAsset，核对包名、版本、清单、加解密与 StreamingAssets。
3. 新导出与增量再导出各检查一次。旧仓库白名单、旧桥、已有 Podfile、依赖脚本和 Manifest 都要有迁移路径。不得复制整个旧构建目录。校验无重复依赖、重复回调或 postprocess 互相覆盖，丢失关键节点时给出可定位错误。核对 Unity bundleVersion、AndroidBundleVersionCode、iOS buildNumber 与实际包一致，版本变更按用户范围执行。

## WebGL

只查 WebGL 时，按上面的通用流程核对目标构建配置、插件与桥接文件是否进入实际导出物。根据目标 SDK 对应版本的接入说明核对网页加载、初始化、授权、回调及失败路径。分别记录导出物、浏览器实测和后台证据，缺项标明未验证。

## Android

- 查 mainTemplate、launcherTemplate、settingsTemplate、baseProjectTemplate、gradleTemplate.properties、所有 Dependencies.xml、AndroidNative、IPostGenerateGradleAndroidProject。检查 `launcher` 是否实际 apply 自有脚本，仓库是否进入 dependencyResolutionManagement，content 过滤是否允许新增模块和传递依赖。留意 Gradle 8 已移除的 compile、重复 AndroidX、命名空间、最小 API、JDK、NDK、ABI、原生库和插件兼容性。
- 查导出后 libs、文件树和 Gradle 图。真正使用的 feature 模块单独解析。升级或移除前后比较各配置，排查强制版本、重复类、丢失的 manifest provider、混淆和签名。排除重复依赖前证明替代实现版本匹配且进入所有变体。用 [检查脚本](checker.md) 复核目标 APK。
- 检查合并 Manifest 和最终 APK 的包名、版本、权限、应用 ID、Activity、Provider、Service、Receiver、queries、scheme 和 OAuth 回调。检查 arm64 等目标 ABI 的 so。适用时核对 16 KB 页兼容。R8 / GUPS / IL2CPP 裁剪下核查 UnitySendMessage 接收对象、反射类、AndroidJavaProxy 接口与回调方法，按需要最小化添加 keep、Preserve 或 link.xml。
- AAB 使用 bundletool validate、build-apks 和目标设备规格生成安装集合，核对 base、ABI 和功能 split。已安装包用 adb 指定设备和用户，pm path 列出全部 APK，逐个计算哈希。商店重签或拆包后不能直接对比源 AAB 和 base.apk 哈希，另核对签名、版本和交付来源。没有一致性证据时标明样本不同。
- 设备验收先检查当前安装和签名。相同包名不同签名时保留原应用，选择经允许的测试环境。冷启动、前后台、断网恢复、重启、场景切换，检查黑屏、崩溃、卡住、回调时机和重复发放。只抓目标进程或 UID 在本次时间窗内的日志。切勿清全机日志。测试后恢复自己修改的测试标志和调试属性。

参考 [Unity Gradle 模板](https://docs.unity3d.com/cn/2022.3/Manual/gradle-templates.html)、[Gradle 依赖诊断](https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html)、[APK Analyzer](https://developer.android.com/tools/apkanalyzer)、[bundletool](https://developer.android.com/tools/bundletool)。

## iOS

- 对照 Unity 插件的 iOS 原生版本表、最低 iOS、Xcode、Swift、UnityFramework 与主应用 target。核查 Podfile、Podfile.lock、Pods/Manifest.lock 或 Package.resolved。使用 Pods 时构建正确 workspace 与 scheme。避免同库同时由嵌入包、SPM 和 Pods 提供。
- 查 PostProcessBuild 的执行顺序与重复导出。检查 target membership、链接参数、动态 framework 嵌入签名、静态库符号、resource bundle、架构、隐私清单、Info.plist、应用标识、URL Scheme、Universal Links、entitlements、AppDelegate / UIScene 转发。按渠道当前文档核查 SKAdNetwork 列表、ATT 提示和同意管理，避免多个 SDK 重复弹窗。识别启动前 SDK 自动初始化。
- 使用目标配置 Archive。检查实际 .xcarchive 或解包后 .app 的 plist、签名、entitlements、Frameworks、PlugIns、PrivacyInfo.xcprivacy 和 dSYM。可用 plutil、codesign、otool -L、nm、dwarfdump --uuid。静态链接结合 Link Map 和符号验证，缺少单独的 framework 文件不直接判失败。核对导出的 IPA 与签名配置。
- 真机验证首次启动、拒绝和允许路径、URL 回调、后台恢复、广告与归因，保留脱敏时间线。模拟器构建不能验证真实 IDFA、投放。无法签名时继续验证工程配置和可执行的编译检查，列明未过环节。

参考 [Apple 第三方 SDK 要求](https://developer.apple.com/support/third-party-SDK-requirements/) 和 [用户隐私与数据使用](https://developer.apple.com/app-store/user-privacy-and-data-use/)。
