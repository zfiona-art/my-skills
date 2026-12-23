# 项目映射、预检与执行契约

这里集中维护配置、格式支持、资源身份与命令行为。预制体参考保留具体组件转换规则；脚本参考保留业务迁移模式，不另设同名参数或覆盖优先级。

## 支持的格式与预检

当前解析器只支持 `source_format=legacy-cc-node`：非空 JSON 对象数组，以 `__id__` 引用 `cc.Node`、挂载组件及 `cc.Prefab` / `cc.PrefabInfo` 元数据；节点包含 `_children`、`_components`、可选 `_contentSize`、`_anchorPoint`、`_trs.array`。缺少尺寸/pivot 时分别使用 100×100 和 (0.5, 0.5)。

`_trs.array` 必须是十个有限数值：位置 xyz、四元数 xyzw、缩放 xyz。缺省时为单位变换；四元数会归一化，零四元数拒绝转换。根和子节点旋转均保留。默认保留根位置，需原项目“根放在 Canvas 中央”的行为时显式设置 `root_position=zero`。

预检检查：单根树、子节点顺序、引用范围、父子一致、重复/循环/不可达节点、组件归属、控件引用类型、布局枚举、配置字段类型及资源映射。ScrollView 的 content 引用节点，Slider/ProgressBar 的 bar/handle 引用 Sprite 组件，EditBox 的背景引用 Sprite、文本与占位引用 Label/RichText；显式组件别名按映射后的类型核对。未提供的可选引用保持原有空引用行为，仍需在 Unity 中核对实际必填项。重复 JSON 键拒绝读取，避免配置或 UUID 映射被后项覆盖。

带 `cc.UITransform`、`_lpos/_lrot/_lscale` 的结构和其他未经实现的变换布局明确拒绝；不把旧格式解析器描述为 Cocos 全版本支持。节点含 `_position/_rotation/_rotationX/_rotationY/_scale` 等替代变换字段时也要求先归一化到支持格式，不忽略这些字段猜测结果。SpriteFrame 为空或缺省时保留透明 Image；非空引用必须含非空 UUID 字符串，不能把错误类型当作缺图处理。结构/引用错误不能用忽略未知组件绕过。

## 项目配置

从 [project-mapping.example.json](../assets/project-mapping.example.json) 复制项目配置，再通过 `--config /absolute/project-mapping.json` 使用。示例中的字体和框架来自原项目，先替换为目标项目实际值。优先级为显式项目配置 > 随附旧项目默认值；目标项目已有约定优先于示例。

| 字段 | 含义 |
| --- | --- |
| `schema_version` | 固定为整数 1；未知顶层字段拒绝读取 |
| `source_format` | 当前只接受 `legacy-cc-node` |
| `component_guids` | 覆盖 Image、Text、Button、Outline、InputField、Slider、GridLayoutGroup、VerticalLayoutGroup、HorizontalLayoutGroup、ScrollRect、RectMask2D 的脚本 GUID；未提供的项沿用转换器默认值 |
| `font` | `{guid, file_id}`；默认 GUID 见组件参考，默认 file_id=12800000。只支持现有 UGUI Text 序列化，不代表换 GUID 就能生成 TMP |
| `text` | `best_fit` / `rich_text` 布尔值；默认 true / false。字号上限仍等于源字号 |
| `root_position` | `preserve`（默认）或 `zero`；只影响根位置，不清零旋转和缩放 |
| `component_aliases` | 自定义类型名映射到已支持的 `cc.*` 类型，必须具有等价字段语义；它复用内置写入器，不执行任意自定义组件或业务字段迁移。不得覆盖已支持组件或 Node/Prefab 等序列化记录的含义 |
| `resources` | 以源 SpriteFrame UUID 为键，值为 `{path, sprite?, file_id?, guid?}`；path 相对 Unity textures 目录。路径禁止绝对路径、反斜杠和 `..`；guid 是与目标 `.meta` 校验用的期望值 |
| `allow_unique_filename_fallback` | 默认 false。开启后允许唯一文件名/模块后缀候选作为回退，必须记录诊断；多个候选仍失败 |
| `prefab_scripts` | 相对输入目录的 `.prefab` 路径 → 根脚本 GUID；单文件模式用输入文件名。路径会规范化（例如 `./View.prefab` → `View.prefab`），规范化后重名拒绝读取；大小写须匹配实际输入。优先于 `--unity-scripts` 的同名类发现 |
| `script_conventions` | 字符串映射：view_base、initialize、destroy、close、show、event_send、event_register、event_remove、storage、asset_loader、async_style、tween。供 Agent 迁移业务脚本时读取，并进入报告；转换器不因此自动生成或改写 C# |

例如显式解决图片改名、图集子 Sprite 与同名页面的脚本选择：

```json
{
  "schema_version": 1,
  "resources": {
    "source-sprite-frame-uuid": {
      "path": "Common/Atlas.png",
      "sprite": "panel",
      "file_id": 213456789
    }
  },
  "prefab_scripts": {
    "Dialogs/Shop.prefab": "0123456789abcdef0123456789abcdef"
  }
}
```

GUID 必须为 32 位十六进制，file_id 为非零有符号 64 位整数。配置只校验结构，字体/组件/脚本 GUID 是否指向正确类型，仍需在目标 Unity 中确认。`prefab_scripts` 只挂根脚本，不自动填充脚本字段。

## 资源身份解析

1. 扫描 Cocos `.meta` 的 `subMetas`，建立 UUID → 源相对图片路径、Sprite 名、四边 Border。相同 UUID 指向不同源身份时失败；不依靠目录遍历顺序选一份。
2. 扫描 Unity 图片 `.meta`，按相对路径保存 GUID、SpriteMode 与子 Sprite internalID。目标图片缺失、GUID 重复或元数据无效时失败。共享目录中可包含未引用的普通纹理或 Spine PNG，不因其 SpriteMode=0 阻止 UI 转换；本次解析实际选中的图片必须使用 Sprite 导入模式。图片存在性检查不等于纹理解码或 Unity 导入验证。
3. 对本次实际引用的 SpriteFrame，优先读取 `resources[uuid]`。未配置时匹配相同相对路径；启用 `--prefix-module` 后可匹配明确的顶层模块前缀命名。唯一文件名回退须单独开启，歧义和缺失都阻止写入。不同源 Sprite 身份自动合并到同一目标 GUID/fileID 时也会失败；确实需要去重时为这些 UUID 全部写明显式映射。
4. Single Sprite 使用 fileID=21300000。Multiple Sprite 使用配置的名称定位子 Sprite，优先从条目 `internalID` 或 `nameFileIdTable` 读取实际 fileID；旧版元数据没有 ID 时，要求配置从目标 Unity 导出的 fileID，禁止猜测。显式 fileID 与可读元数据冲突时失败。
5. Border 更新使用同一份已解析身份：Single 更新 importer 的 spriteBorder，Multiple 只更新对应子 Sprite 的 border。保留其他 Sprite、GUID、换行及任务外纹理；只更新本次引用的图片。多个源 UUID 映射到同一目标 Sprite 却提供不同 Border 时失败。

`--skip-borders` 只禁止写入目标 Border，不改变源九宫格对应 Image 的 Sliced 规则；调用者须确认目标 Border 已正确。显式 UUID 映射也可用于源 metadata 未提供该 UUID 的情况，此时不推测源 Border，报告中的 border 为 null。非这里覆盖的图集/压缩 UUID/元数据版本需补充解析与样例后才算支持。

## 未知组件与报告

默认 `--unknown-components error`：遇未知挂载组件停止，报告源文件、节点、组件索引与类型。只有明确接受部分转换时使用 `warn`，它跳过未知组件、输出 stderr 诊断，并在 JSON 报告中标记 `lossy=true`。这不等于完成业务迁移；应迁移该脚本后挂载/绑定并验收。`warn` 不解释被跳过组件的内部字段，也不忽略无主记录、对象引用错误、组件归属错误或不支持的格式。

内置组件只覆盖组件参考和实现中列出的属性；事件回调、自定义材质/动画、非矩形 Mask 或其他源特性需按实际项目补充，不能将生成 UGUI 组件视为完整行为还原。

每次 CLI 执行在 stdout 输出 JSON：status、有效配置、源/目标路径、资源 GUID/fileID、诊断、lossy 和计划修改的纹理元数据；失败时包含 error 并返回非零。`--report` 可另外保存到一个新的、独立的 `.json` 文件，已存在报告不覆盖；报告目录无效时在转换前报错。保存采用独占创建，避免覆盖执行中由他人新建的同名报告。若资产转换已完成但报告保存失败，返回非零，stdout JSON 保留实际资产阶段并增加 `report_error` / `error`；不能把这种情况误记为资产未写入。

## 批量输出与写入边界

- `--batch` 保留输入目录相对路径，例如 `a/Same.prefab` 和 `b/Same.prefab` 分别输出到对应子目录。大小写折叠后的路径冲突也失败；输出不得放回源 prefab 目录内部。
- 默认不覆盖已有输出；`--overwrite` 才允许更新指定 Unity prefab 内容，不修改其 `.meta` GUID。生成的内部 fileID 不提供已有预制体的增量稳定性保证，有外部节点引用/变体时必须额外核对，不能用此工具盲覆盖已接入页面。
- 全批次先完成格式、组件、资源、目标路径检查并在临时目录渲染，随后才更新 prefab 与相关纹理 `.meta`。预检或渲染失败不写这些资产；提交前检测到文件变动则停止，进程内写入异常会尝试回滚。不是跨进程或断电事务。
- `--dry-run` 做同样的预检、身份解析、Border 计划和 YAML 渲染，但不写 prefab/纹理 `.meta`；显式 `--report` 是允许的报告输出。dry-run 不等于 Unity 已导入。
- 图像文件需要预先复制/导入到目标 textures 路径；转换器不负责搬运图片、安装依赖或配置 TextureImportSettings。Sprite PPU 等目标导入策略沿用项目/相应资源技能。

## 验证命令

从本 skill 根目录运行：

```bash
python3 -B tests/test_converter.py
```

样例验证格式拒绝、数据保留、资源身份、参数、输出保护与报告；实际目标还需 Unity 导入、编译、字段绑定、视觉及交互验收，按任务区分 Editor 和设备验证。
