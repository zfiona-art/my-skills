# Unity SDK 接入与验收

在 Unity 项目中使用 `$unity-sdk-integration`，可以接入、升级、移除 SDK，排查依赖遗漏，或验证导出工程、成品包和真机表现。每次只验收当前目标平台。

## 快速开始

在 Codex 中打开 Unity 项目，复制任意一条指令即可。SDK 名称可按需替换。

**检查所有 SDK**

```text
使用 $unity-sdk-integration 检查当前项目的 SDK 有没有漏依赖，只检查，不改代码。
```

**接入 SDK**

```text
使用 $unity-sdk-integration 按官方文档接入 Kochava，同步修改 Unity 导出脚本。
```

**检查已有 APK**

```text
使用 $unity-sdk-integration 检查我上传的 APK 是否包含完整的 Kochava 依赖。
```

**升级 SDK**

```text
使用 $unity-sdk-integration 升级 AppLovin MAX，并检查广告适配器是否兼容。
```

**移除 SDK**

```text
使用 $unity-sdk-integration 移除 Adjust，保留其他 SDK 仍在使用的依赖。
```

**真机验收**

```text
使用 $unity-sdk-integration 用测试广告在真机上验证 MAX 激励广告能否展示，奖励是否只发一次。
```

## 覆盖范围

| 类别 | 支持的 SDK 或组件 | 重点检查 |
|---|---|---|
| 广告变现与同意管理 | AppLovin MAX、Google AdMob、TopOn、TradPlus、Kwai Ads、Google UMP | 按实际渠道核对适配器、底层 SDK、授权顺序、展示、激励与收入 |
| 安装归因 | Kochava、AppsFlyer、Adjust、Tenjin | 安装来源、标识采集、归因回调、深度链接及事件上报，按目标能力选择 |
| 数据统计与监控 | Firebase Analytics、Crashlytics、数数、神策、自研 BI | 事件字段、去重、重试、业务回执、崩溃符号与后台记录 |
| 其他插件 | 资源管理（YooAsset）、代码保护与混淆（GUPS、Obfuz）、ASL | 资源加载、发布包保护与回调、ASL 初始化结果和清理 |

“所有 SDK”仅涵盖当前平台实际使用或明确要求接入的范围。优先根据指定平台或待检产物确定目标，其次查看构建命令、导出目标或 Unity 当前构建平台。例如，检查 APK 时只报告 Android 结果。

不接入或验收登录 SDK、小游戏平台、本地通知、远程推送、音频广告及 ASL 以外的私有定制 SDK。这些类别不列为缺项。

## 如何避免漏依赖

1. **从功能列出必需模块。** 根据插件版本和原生平台官方文档逐项核对。以 Kochava 为例，Google Play 安装来源需要核对 Google Measurement 和 Install Referrer，App Set ID 还需检查 App Set 库。需要广告 ID 时另查 Google Tracking、Ads Identifier 和最终清单中的 AD_ID 权限。
2. **追踪依赖由谁提供。** 区分 Unity 插件声明、原生工程直接声明、传递依赖和本地二进制。使用 EDM4U 时检查 `Dependencies.xml`、解析器、仓库和最终解析结果。EDM4U 只参与依赖检查，问题归入受影响的 SDK，不单独验收。
3. **核对导出工程与成品。** 检查同一构建变体的依赖树或锁文件、原生库、权限和桥接符号。修改导出流程后在隔离目录再次导出，确认自维护配置仍然保留。
4. **按证据分别判定。** 编译成功不能证明模块已进入成品。包内存在对应类也不能证明真机采集成功。分别记录启动、授权、回调、业务处理和后台接收情况。缺少设备或后台证据时标记为“未验证”。

## Android 静态检查工具

[check_android.py](scripts/check_android.py) 使用 Python 3.9+ 和 Android SDK Build Tools 的 `aapt`。准备同次构建的 Gradle 运行时依赖树、独立 APK 和项目检查配置，按[执行示例](references/checker.md)运行。它只读本地文件，不启动应用。

- [Kochava 示例配置](references/kochava-google.json) 对应 Mining 的 Android 集成方式。复制后按实际版本、模块归属和授权目标调整，避免套用示例版本。
- 退出码 `0` 表示配置内静态项通过，`1` 表示检查不符，`2` 表示输入、工具或解析不完整。
- AAB、拆分 APK 和动态加载场景按[平台检查指南](references/platforms.md)另行核验。无法确认依赖树与原包同源时，分开报告两者的结果。

## 文件导航

| 文件 | 用途 |
|---|---|
| [SKILL.md](SKILL.md) | 任务分流 |
| [工作流程](references/task.md) | 任务范围、工作流程与验收边界 |
| [实施与回归](references/implementation.md) | 依赖排查、源头修改、导出和最小回归 |
| [平台检查](references/platforms.md) | Unity 导出、Android 和 iOS 成品检查 |
| [广告与其他插件](references/channels.md) | 广告聚合、适配器、回调及三类插件 |
| [数据与归因](references/measurement.md) | 归因模块、事件、BI 和崩溃监控 |
| [项目经验](references/experience.md) | 历史问题、代码入口与回归用例 |
| [验收记录](references/acceptance.md) | 依赖表、功能用例和结论模板 |

## 提交排查任务时提供什么

| 现象 | 建议附上的材料 |
| --- | --- |
| Unity 能编译，导出后缺少类 | 目标平台、插件版本、构建变体、导出日志和依赖树 |
| 广告能播放，奖励偶尔重复 | 测试广告位、复现步骤、同一次展示的回调顺序与奖励流水 |
| 事件已调用，后台查不到 | 测试环境、事件名、时间范围、授权状态和脱敏后的收发记录 |

例如，可指定“用 $unity-sdk-integration 只排查 Android 激励广告重复发奖，按展示、回调、入账三个环节列出证据”。提交日志前请隐去密钥和个人标识。
