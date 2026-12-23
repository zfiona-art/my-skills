# 归因、分析和崩溃

官方入口整理于 2026-12-17。每次按实际版本重查安装、可选模块、数据授权、迁移和测试章节。先确定这个平台由 Unity、原生桥还是聚合 SDK 启动，避免重复初始化、重复上报和使用另一个应用的凭证。

## Kochava

先读 [Unity SDK](https://support.kochava.com/articles/unity-sdk/)、[Android SDK](https://support.kochava.com/articles/android-sdk/) 与 [官方验收指南](https://support.kochava.com/articles/sdk-integration/321-testing-the-integration-with-kochava/)。不要将 Unity 插件版本填进原生 Maven 版本。

| 需要的功能 | 核对项 | 验收证据 |
|---|---|---|
| 基础启动 | Unity Measurement、对应平台 Base / Core、原生桥、R8 配置、正确 App GUID | 启动一次、版本和安装 ID 状态、首个配置请求成功 |
| Google 安装来源 | Google Measurement 与 com.android.installreferrer:installreferrer | Referrer 客户端状态、来源字段与时间是否符合安装方式 |
| Google 应用集 ID | Google Measurement 与 com.google.android.gms:play-services-appset | 服务可用、ASID 采集状态与安装载荷 |
| Google 广告 ID | 按目标和授权启用 Google Tracking、Google Measurement、com.google.android.gms:play-services-ads-identifier，核查最终 AD_ID 声明 | 同意且设备支持时检查 ADID 是否有效并进入载荷。拒绝、删除 ID 或服务缺失时检查相应降级 |
| Apple 追踪 | 需要 IDFA 时核实当前版本 Apple Tracking、ATT 与授权时机。按需求查 Apple 搜索广告、Google iOS 转化模块 | 允许和拒绝两条路径，区分 IDFA 和 IDFV |
| 渠道归因 | 注册安装归因回调、启动、服务请求、结果解析、首次与缓存处理 | 分别记录 retrieved、attributed、firstInstall、network 和 campaign 的存在性，以及 Unity 和业务层回调 |
| 收入 | 广告平台收入回调、SDK 事件规范、币种、单位和触发时机 | 同一展示只入账一次，与聚合平台金额核对 |

### 防止再次漏掉 Google Tracking

- UPM 路线查 `com.kochava.measurement`、`com.kochava.measurement.google`、`com.kochava.measurement.googletracking` 的实际安装、平台限位和原生依赖注入。先核对随版本提供的插件说明，不再机械叠加同名 AAR。
- 嵌入式路线逐个展开 Plugins/Android。曾有版本只带 KochavaCore、KochavaMeasurementBase、KochavaMeasurementR8Config，缺少 Google 两个扩展。核实 Base 的真实版本，匹配 `com.kochava.measurement:google` 和 `com.kochava.measurement:googletracking`，查 POM 中对 Google、Base、Core 的要求。保留需要的三个 Google 底层库。检查仓库 `https://maven.sdk.kochava.com` 的模块过滤、新导出和旧白名单迁移。仅在 Base 和 Core 已由本地 AAR 完整提供时排除重复副本。
- 若宿主以 Java 类名转发 Unity 回调，检查 Release mapping 和方法。Mining 曾需保留 `com.kochava.measurement.base.internal.ExecutedAdvancedInstructionListener.onExecutedAdvancedInstruction(java.lang.String)`。版本变化先查实际接口，避免复制所有旧规则。
- 诊断构建临时开启受控 Trace。逐步确认模块启动、采集成功、install 载荷字段、HTTP 和业务 success、get_attribution、Unity 回调与 BI。记录存在性和有效性，不记录原始 ID、完整 Referrer、GUID 或用户数据。检查时间窗口，区分本次结果与上次缓存。仅有 Info 启动日志时不能声称收到了归因回调。
- `retrieved=true, attributed=false` 表示已取回但没有匹配归因。`firstInstall` 另行判断。ADB 安装显示 organic 只能证明该场景，验证付费归因需授权的测试设备、供应商测试链接、目标商店安装和后台匹配。避免清除生产归因记录。非 Google 商店先确认适用的独立商店模块。

## 其他归因

| SDK | 实施核对 | 验收 |
|---|---|---|
| [AppsFlyer Unity](https://dev.appsflyer.com/hc/docs/unity-plugin) | 开发者配置、iOS 应用标识、启动与回调对象生命周期，注册 conversion / deep link。按目标核对广告收入模块、购买连接器与原生依赖。 | [测试集成](https://dev.appsflyer.com/hc/docs/testing)，新安装和复访、普通和延迟深链分别验证。确认归因数据进入业务层，避免旧新收入 API 双发。 |
| [Adjust Unity](https://dev.adjust.com/en/sdk/unity/) | 先区分 v4 / v5 API，核对应用令牌、环境、签名组件、事件令牌、归因监听、Referrer 和重归因路径。 | 沙箱验证会话、事件、回调、广告收入和深链，检查正式配置不会残留沙箱或详细日志。 |
| [Tenjin](https://github.com/tenjin/tenjin-unity-sdk) | 按插件或原生文档核对商店、连接时机、前后台重连、用户标识映射与归因异步回调。 | 核对测试事件、真实渠道字段、回传 Unity 的顺序。空回调保持未知，不能主动写为 organic。留意工程同时声明多个 MMP。 |

## 统计与 BI

1. 将埋点表落实为事件、触发条件、字段类型、公共参数、目的地、去重键和重试策略。区分首次安装、注册、登录、活跃和广告事件。核实不同目的地的允许字段、保留字、长度、数值范围和时间单位。避免把所有业务事件一律发给归因平台。
2. 对空值和非法类型做边界测试。无 SIM 时检查 sim_mcc_mnc、net_mcc_mnc、isp 的值和 SDK 对空字符串的处理。用户要求修复时按目标 SDK 规则只处理相应目的地，保留有效前导零和其他 BI 契约，不伪造运营商。只要求检查或明确不修时仅报告。
3. 单次事件对账覆盖业务触发、SDK 入队、网络回执和后台事件。测断网、超时、批次部分失败、重启补发、账号切换、重复回调及暂停恢复。HTTP 200 需结合业务成功码。DebugView、调试环境与正式报表分列。

- [数数 Unity](https://docs.thinkingdata.cn/ta-manual/v3.7/installation/installation_menu/client_sdk/game_engine_sdk_installation/unity_sdk_installation/unity_sdk_installation.html) 与 [神策调试](https://manual.sensorsdata.cn/sa/docs/debug_real-time_data_query/v0300) 分别核对版本、项目端点、访客和账号关联、自动采集与手动事件冲突、超级属性和退出登录。原生接入另查原生 SDK 版本和 Gradle 插件织入结果。
- [Firebase Unity Analytics](https://firebase.google.com/docs/analytics/unity/get-started) 按包名核对 google-services.json 或 GoogleService-Info.plist、依赖就绪和初始化。用 [DebugView](https://firebase.google.com/docs/analytics/debugview) 核对测试设备、事件、参数、次数，结束后恢复调试开关。
- [Crashlytics](https://firebase.google.com/docs/crashlytics/unity/get-started) 查运行库、构建插件、异常捕获、mapping、IL2CPP 符号与 dSYM。仅在允许的测试构建触发受控异常或测试崩溃，重启后确认后台出现对应版本和可读堆栈。仅有 Gradle 插件、配置文件或无崩溃启动不构成通过。
