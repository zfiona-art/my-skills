# 广告与其他插件

## 广告聚合

1. 按平台、广告形式、广告位、国家或渠道确认实际使用的网络。分别列出聚合 SDK、适配器、广告源原生 SDK、仓库、初始化归属、所需 App ID、应用配置及隐私传递。查供应商兼容矩阵。后台启用名单、工程安装名单、实际填充名单分开记录。
2. 核对 Unity 插件与 Native SDK 版本、依赖声明（使用 EDM4U 时查 Dependencies.xml）、Gradle 或 Pods 解析、Android Manifest 与 iOS plist。检查 Adapter class 和原生网络 SDK 都在包里。某些中介还需要专用仓库和 iOS SKAdNetwork 清单。避免 Unity 插件与原生代码重复初始化。
3. 建立事件时间线。按授权先注册监听，再初始化、加载、展示、记录展示、处理 reward / hide / fail / revenue 并预加载。区分关闭、奖励和收入，容忍合法的不同回调顺序。失败、超时、取消不可误发奖励。重复回调只结算一次，晚到的有效奖励按供应商协议处理。用展示或请求标识关联，避免复用错误 placement。广告关闭后恢复游戏运行状态、背景音乐、输入和场景。
4. 在测试环境按网络和广告形式逐项验证。至少覆盖用户需要的激励、插屏、Banner 或开屏场景，含无填充、切后台、弱网、重复点击和回退。初始化成功不代表网络可用。只测聚合层不代表每个渠道填充。服务返回无填充需保留错误域、码、配置和适配器状态，不能承诺成功展示。
5. 金额按回调文档区分货币单位、微单位、eCPM 和单次收入，保留 currency、precision、network、format、placement。核对 MAX、Kwai、Firebase、MMP 和自建 BI 的各自事件与去重，切换聚合方案后关闭重复的旧原生上报。

| 路线 | 查证与专属检查 |
|---|---|
| [MAX Unity](https://github.com/AppLovin/AppLovin-MAX-Unity-Plugin) | 查 Integration Manager、Adapter 版本及原生依赖，跑 [Mediation Debugger](https://support.applovin.com/en/max/unity/testing-networks/mediation-debugger)。逐一测目标网络。 |
| [AdMob 测试广告](https://developers.google.com/admob/unity/test-ads) | 区分 App ID、广告位 ID 与中介配置。适用时用 [Ad Inspector](https://developers.google.com/admob/unity/ad-inspector)。若使用 [UMP](https://developers.google.com/admob/unity/privacy)，按文档更新同意状态、检查 CanRequestAds 和隐私选项，避免两条成功路径重复请求。 |
| [TopOn](https://help.toponad.net/docs/Unity-SDK-initialization) 与 [TradPlus](https://docs.tradplusad.com/docs/tradplussdk_android_doc_v6/sdk_test_android/test_tool/) | 检查 TopOn 核心、Tramini 与 [测试工具](https://help.toponad.net/docs/Testing-tools-Beta-lXhy)。TradPlus 对照交付版本及 adapter 后缀、TP Exchange 和第三方库。 |
| Kwai Ads | 查对应版本海外变现 SDK 的交付说明和 demo，核对 API / Impl 配对、依赖、激励和插屏监听。若项目规定 MAX 优先，验证无填充再回退且两端不会同时展示。不要把营销 API 当成广告变现接口。 |

广告源清单按实际依赖选择。此前工程出现过 Google AdMob、Meta Audience Network、Pangle、Unity Ads、AppLovin、ironSource、Mintegral、InMobi、Vungle、Bigo、Fyber、Moloco、Chartboost、BidMachine、Yandex、myTarget、Helium 和 TP Exchange。对每个选中的源查聚合商的该源适配页和网络原厂要求，不将这份名单作为默认安装列表。

## 其他插件

仅检查当前平台实际使用或明确要求接入的以下三类。按安装版本核对文档和构建配置，分别记录静态证据和实际功能测试结果。

| 类别 | 接入检查 | 验收 |
|---|---|---|
| 资源管理（[YooAsset](https://www.yooasset.com/docs/guide-editor/QuickStart)） | 核对资源包名、运行模式、版本、清单、加解密与内置资源路径。 | 在目标包中初始化并加载代表性资源，使用热更新时再验证更新与断网恢复。 |
| 代码保护与混淆（GUPS、Obfuz） | 核对实际启用的保护范围、构建顺序、反射和原生回调保留规则。 | 确认发布包确实启用保护，验证冷启动、首场景、资源反序列化及 SDK 回调。 |
| ASL | 核对当前平台原生库、Unity 桥、凭据来源和初始化时机。参考 unity_game_arrow 的 Assets/ASL/ASL.cs、MaxAdsManager.InitAsl 和 AslManager，是否等待 MAX 以本次集成要求为准。 | 真机验证 InitializeSDK 和回调结果。按对应版本区分成功、失败与空凭据，不能收到任意回调就判成功。验证防重复初始化、Cleanup 和重新初始化，排除编辑器模拟成功。 |
