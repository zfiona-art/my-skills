# Android 依赖与 APK 静态核验

脚本使用 Python 3.9+ 标准库和 Android SDK Build Tools 的 aapt。只读本地输入，不联网、不反编译业务代码、不运行应用。先核实 SDK 文档，再将 [示例配置](kochava-google.json) 复制到临时证据目录，按目标项目、变体、平台和授权能力调整。示例仅适用于 Mining 的原生混合方案，不能当作所有项目的统一版本要求。

只有原 APK、无同次构建依赖树时，按[Android 成品检查](platforms.md#android)及[独立命令](#独立-apk-原件检查)核查原件。跳过输入不足的组合脚本，注明依赖解析未验证，不用重打包结果补证。

## 输入如何确定

- `modules` 记录 Maven 坐标和经核实的最终版本字符串。无直接 Maven 坐标的本地 AAR 单独核对文件、来源、校验和及版本，不硬填虚拟坐标。对仅含本地 AAR 的方案可填空对象。
- `direct` 是希望**在所查模块的根层**单独持有的依赖，必须是 modules 的子集。由 EDM4U 或 unityLibrary 提供且已确认生命周期的依赖，可以在 launcher 的检查中仅要求解析到，再对真正的持有模块独立检查。不要为通过测试删除检查项。供应商替换版本后用 dependencyInsight 记录原因。
- `classes` 至少一个，填可从原生 AAR 或官方 API 确认的具体类全名，包括桥接、适配器和底层库。若某条 JNI 接口按名称反射，另查 mapping 原名和方法签名，并实测回调。R8 可能内联、合并或裁剪类，需人工解释差异，不能以宽泛 keep 规则掩盖。
- `permissions` 填该目标真正需要在最终 Manifest 声明的 Android 权限。可为空列表。另查 maxSdkVersion、运行时授权和 manifest 合并来源。示例为需要 Google 广告 ID 的构建，若项目明确禁用跟踪，还要反查广告中介是否间接带入权限及初始化。

## 执行

在导出的 Android 工程根目录运行。设置 SKILL 为此技能所在目录，OUT 为本次独立证据目录，APK 指向同次实际构建的独立 APK。用工程指定 JDK 和 Gradle。没有 wrapper 时选工程匹配的 Gradle 可执行文件。示例以 launcher 和 release 为例，其他变体用实际模块和完整 flavor 名，例 `googlePlayRelease`。

```sh
./gradlew --console=plain :launcher:dependencies --configuration releaseRuntimeClasspath > "$OUT/release-tree.txt" &&
python3 "$SKILL/scripts/check_android.py" --tree "$OUT/release-tree.txt" \
  --profile "$OUT/profile.json" --variant release --apk "$APK" \
  --package "$APPLICATION_ID" > "$OUT/static-check.json"
```

需要时增加 `--mapping /path/to/mapping.txt` 和 `--aapt /path/to/build-tools/version/aapt`。只能使用同一次构建的 R8 mapping。先看退出码和 JSON 中的失败项，再定位来源。

```sh
./gradlew --console=plain :launcher:dependencyInsight --dependency play-services-ads-identifier --configuration releaseRuntimeClasspath
```

## 独立 APK 原件检查

只需设置 APK 为原件路径，不依赖 Gradle。

```sh
apksigner verify --verbose --print-certs "$APK"
apkanalyzer manifest print "$APK"
apkanalyzer dex packages --defined-only "$APK"
```

## 组合脚本结果

- 退出 0 表示所给配置对应的静态检查通过。1 表示项目不符。2 表示输入、工具或解析不完整。报告必须是单配置英文纯文本，脚本拒绝变体不匹配、解析失败、缺少成功标记。JSON 含 APK、依赖树和规则文件的 SHA-256，保留对应输入。名称以 release 结尾的变体还会检查 APK 未开启 debuggable。
- 比对实际 DEX class_defs，而非字符串命中。支持独立 APK 的常规 multidex 035、037–040。AAB、split APK、DEX 容器、加固或动态加载请走 [平台检查](platforms.md) 和供应商工具。替换模块、动态版本、平台 BOM、约束和扁平 AAR 仍需人工复核。Gradle 版本选择不等价于 APK 内二进制版本认证。
- 此工具不自动证明 tree 与 APK 同源、正式构建来源、签名、R8 方法保留、配置注入或运行时行为。必须比对构建任务、版本、时间、SHA-256，必要时以同次构建报告和设备回调补证。提交给接收方的 JSON 去除本地敏感信息。
