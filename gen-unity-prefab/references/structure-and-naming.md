# UGUI 层级、节点和图片命名

生成前读取此规范。优先级：用户明确要求 > 项目已用规则 > 以下默认规则。先抽查同类页面和共享组件，记录本次采用的规则。新项目和没有规则的新页面使用默认规则；旧页面不要为了统一名称破坏脚本路径、动画路径、UnityEvent、资源地址或既有引用。

## 层级结构

- 一个页面一个 RectTransform 根。预制体文件名与根名一致，用 PascalCase 语义名，例如 RewardView、SettingsPanel；名称不代表必须挂同名脚本。
- 根节点通常不额外添加 Canvas、CanvasScaler、GraphicRaycaster、EventSystem。继承目标项目的宿主 Canvas；独立 Canvas 是项目要求时才沿用。
- 按视觉归属、适配与交互边界组织，保持够用的层级，不为每张图增加空父节点。背景/遮罩先于面板，装饰不遮挡点击。关闭按钮跟随面板，图标和标签跟随对应按钮。
- 下例假设代码监听关闭与确认按钮，并更新奖励图标和数量。弹窗默认采用下面结构；全屏页使用第二种结构。content 和 SafeArea 是新页面的默认建议，不能作为旧页面一票否决项。有安全区需求时按 [分辨率与安全区规范](resolution-and-safe-area.md) 复用项目组件或引入随附 SafeAreaAdapter，不能只有空 SafeArea 分组便声称已适配。

```text
RewardView                         RectTransform（页面根）
  Backdrop                         Image（需要遮罩时）
  content                          RectTransform（整体面板）
    Panel                          Image（可伸缩底板）
    Header                         RectTransform（确有分组需要时）
      Title                        Text / TMP_Text（静态标题）
      btnClose                     Button + Image
    Body                           RectTransform
      imgReward                    Image
      txtAmount / tmpAmount        Text / TMP_Text
    Footer                         RectTransform
      btnConfirm                   Button + Image
        ConfirmLabel               Text / TMP_Text（按钮文案）
```

```text
HomeView                           RectTransform
  Backdrop                         Image（全屏背景）
  Board                            RectTransform（需要时独立布局）
  SafeArea                         RectTransform（项目方案或随附 SafeAreaAdapter）
    Header                         RectTransform
    Footer                         RectTransform（底部避让按项目方案）
  Overlay                          RectTransform（确有本页浮层时）
```

示例只表达层级归属；SafeArea 的实际避让范围以 [共享适配规范](resolution-and-safe-area.md) 和所挂组件为准，名称本身不代表四边均已处理。只创建实际需要的分组。HUD 的顶栏和底栏按各自锚点布局；背景和棋盘不因避让顶部刘海整体缩小。World Space 或局部相机 UI 按目标 Canvas 的坐标和裁切范围适配。

列表采用组件职责明确的结构，如 Rewards / Viewport / Content / itemReward。仅当代码需要操作 ScrollRect 时才将 Rewards 命名为 scrollRewards。Viewport 配置需要的 Mask/RectMask2D，ScrollRect 内部引用正确；Item 的图标、文本与按钮留在 Item 层级。复用组件按独立语义划分，可使用嵌套预制体；已有变体不展开、不断开关系。

## 节点命名

- 使用 ASCII 字母/数字、可作为 C# 标识符的名称，不带空格、斜杠、括号或设计工具自动编号。保留项目既有名称是例外，记录原因。不直接沿用 Frame 123、Group 5、图层副本等源名称。
- 只有代码需要直接引用的节点或组件才使用项目 `PrefixComponentMap` 中的前缀。其余节点使用不匹配映射前缀的语义名，例如 `Panel`、`Title`、`ConfirmLabel`。
- 先核对已有脚本或明确的交互、数据刷新、显隐和动画控制需求。没有明确引用需求时不预留前缀，也不为命名生成脚本。仅由 UGUI 内部引用、自动本地化或自动播放的节点无需前缀。
- 需要绑定时，按实际映射选择对应组件的前缀，后接 PascalCase 语义名。下表中的组件示例均以代码需要引用为前提。Item 根沿用独立的作用域规则。

| 类型 | 默认名称示例 |
| --- | --- |
| GameObject（需绑定节点本身） | goPanel、goEmpty |
| Button | btnConfirm、btnClose |
| UGUI Text / InputField | txtBalance、inputEmail |
| TMP_Text / TMP_InputField | tmpBalance、tmpInputEmail |
| Image / RawImage | imgReward、rawAvatar |
| Toggle / Slider / ScrollRect | togMusic、sliderProgress、scrollRewards |
| 需要独立操作的 RectTransform | rectCardContainer |
| 可复用列表项根 | itemPaymentCard |
| 纯装饰、普通分组 | Backdrop、Header、Body、Footer、PanelWood |

项目仅有 Text 或仅有 TMP 时选其实际类型，不同时创建两个文本节点。纯装饰图使用无前缀名称。新增 RawImage 等前缀时在交接说明中注明，不能假设脚本工具已有映射。

同一父节点下名称唯一；页面内的控件名在页面范围唯一，Item 子控件在各自 Item 范围唯一。不同 Item 可重复 btnSelect 等内部名称。只有代码需要分别引用且序号有固定含义时才用 imgHeart1、imgHeart2；列表顺序通过实例/数据表达，不用 btn1、Image2 代替语义。

## 图片文件与 Sprite 命名

- 默认格式为 Scope_Type_Purpose[_State].png，各片段使用 PascalCase：Common_Icon_Cash.png、Common_Logo_PayPal.png、Reward_Bg_Panel.png、Common_Btn_Primary_Normal.png、Settings_Toggle_Off.png。
- Scope 以共享范围或页面命名：跨页复用用 Common，页面专用用页面语义。Type 可选 Bg、Panel、Btn、Icon、Logo、Decor、Progress；同一批资源保持一致。不要把页码、PSD 图层 ID、Figma node-id、哈希或随机编号放进运行时名字。
- 同一视觉资源只保留一份名称。位置、透明留白、显示尺寸和可用 Image.color 还原的颜色不单独复制；真正不同的轮廓、状态或材质才保留变体。状态使用 Normal、Pressed、Selected、Disabled、On、Off 等具体语义，不用 New、Final、Copy。
- 默认保留源像素，不将导出倍率写成节点尺寸。确实需要多分辨率资源时才使用项目既有的 @2x 等约定，并记录 1× 逻辑尺寸。
- 单图 Sprite 名与文件主名一致；多 Sprite 图集的子资源也使用稳定语义名。项目已有图集、目录和动态资源键优先沿用；移动/改名走 Unity 资源操作并保留 .meta，核查动态地址后再执行。
- 保存源名称到最终节点/图片名的映射，以及 PSD 画板/图层、蓝湖快照/节点、Figma file/node/version、导出倍率、PNG 尺寸、九宫格边界和复用页。不要丢失溯源信息来换取短文件名。

## 验收

从磁盘重载后逐页检查根名与文件名、同级重复名、每个映射前缀对应的代码用途和实际组件、背景/遮罩顺序、按钮归属、Item 边界、图片/图集引用与命名。旧项目的保留例外记录原因。发现问题先修新建内容；涉及已有业务路径的改名需先查使用方并保持引用，不能批量替换。命名和结构检查不依赖页面脚本或字段绑定工具。
