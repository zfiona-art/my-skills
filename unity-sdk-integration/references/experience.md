# 项目经验与回归用例

这些是历史线索，不能替代本次用户目标、当前分支和版本文档。项目目录可能已迁移。若本机有对应仓库可用 git show 查看，不切分支。不给其他应用复制任何凭据。

## Mining 复盘

| 症状 | 证据线索 | 回归操作与预期 |
|---|---|---|
| SDK 能启动，Google 标识采集不全 | unity_game_mining 的 4c818b4f、3e72e904、a17c1d5c。Unity 包 7.1.0 对应当次原生 Base 6.2.0 | 按能力核对 Google Measurement、Google Tracking、Install Referrer、App Set ID、Ads Identifier。白名单只有 google 时验证 googletracking 也可解析。分开测权限、非零值、请求字段和渠道回调。 |
| 清理 Adjust、神策时连带移除共享库 | 9d56304d、40264d4d | 在副本移除一个提供者，对照最终运行时依赖树。仅依赖其他广告源带入广告 ID 时，删除渠道可能导致降版或漏库。补到正确的持有模块，核对冲突和重复类。 |
| 协议后黑屏，Debug 未复现 | 7e4e02ca | Release 开混淆，核对 Java 接口和方法名、Unity 回调和首场景。只保留必要符号，避免关闭整个 R8。 |
| 原生工程能打包，下次导出又丢 | Assets/Editor/NativeSdkExport.cs、AndroidNative/launcher/dependencies.gradle | 查备份列表、覆盖策略、仓库白名单、旧 compile 声明和 apply 顺序。空目录导出、覆盖旧目录、再次执行后均比较。Unity 与 Gradle 同时检查版本号。 |
| 无 SIM 每次活跃事件有三条警告 | SDKUtils.java、AndroidPlatform.cs、KochavaManager.cs | 复测无 SIM、单 SIM 和缺网络代码。isp 和 net_mcc_mnc 可能同源。区分单字段拒收和整次安装失败。此前用户取消过一次修改，不把该尝试当成已合入方案。 |
| 发布包签名或包名与测试证据不一致 | 曾分别用独立包名 Trace 诊断和原包名 Info 冷启动 | 对照 APK 哈希和设备安装。独立包的 HTTP 200 和 Unity 回调不能归到原包。调试签名 Release 可测混淆，不能证明正式签名配置可用。 |
| 首次弹窗还没同意就开始 SDK 请求 | AppEntrance、原生自动初始化、首个协议页面 | 获取有时间戳的启动和请求顺序。按要求检查允许前、允许后、拒绝和撤回状态，记录实际行为与差异。 |

## 可复用的工程入口

| 需要找的实现 | 工程与定位 | 注意点 |
|---|---|---|
| Kochava + MAX + BI | unity_game_mining 的 AppEntrance、BiTransport、KochavaManager、MaxAdManager。unity_game_drill 的 GameMgr、LogEventManager | Drill 当时的 Kochava 和 MAX 初始化受 iOS 宏保护。复制 UPM 清单不能证明 Android 路径可用。 |
| MAX 回退 Kwai，Firebase 广告收入 | unity_vite_choices 的 AppEntrance、KwaiAdManager、FirebaseManager | 首选失败时测试备用网络。收入事件使用实际展示渠道和真实金额，排重。 |
| AppsFlyer 和数数 | unity_game_arrow 的 AppEntrance、AppsflyerManager | 不同 Arrow 分支差别大。先核对当前版本的初始化时序和自动事件。 |
| Tenjin 和数数 | unity_arrow_waltz 的 AndroidNative/launcher/sdk.gradle、GameActivity、AnalyticsBridge | 原生依赖同时有 AppsFlyer 和 Adjust 不能证明都调用。 |
