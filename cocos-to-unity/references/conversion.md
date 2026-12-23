- 先读取 [项目配置、格式预检与资源身份契约](project-mapping.md)，按目标项目填写 [配置示例](../assets/project-mapping.example.json)，通过 `--config` 使用；组件、字体与脚本框架不能按原项目默认值盲用。

- 预制体分支负责忠实转换源层级、坐标和组件数据；源 anchorPoint 映射到 pivot，不直接作为 Unity anchors。手机/iPad 响应布局属于转换后的独立适配步骤：任务涉及适配时使用 [共享适配规范](../../gen-unity-prefab/references/resolution-and-safe-area.md)，不在基础转换时擅自重排源页面。

## 转换器使用与限制

从本 skill 根目录执行 `python3 scripts/convert_prefabs.py --help`。单文件/批量命令见预制体流程；参数、覆盖策略和支持范围统一见 [执行契约](project-mapping.md)。至少指定四个路径；建议先用 `--config` 和 `--dry-run` 检查，再执行转换。批量保持相对目录，未知组件默认报错，不再静默跳过。失败返回非零并输出诊断报告。

## 验证与交付

先用代表样例核对源节点顺序、RectTransform 引用、pivot/anchors、尺寸/缩放、图片 UUID/GUID、透明度、文本、Slider FillRect 和九宫格，再从磁盘重载并在目标 Unity 中检查 Missing Script、缺失资产和实际画面。纯工具输出不等于 Unity 导入或设备验收。
