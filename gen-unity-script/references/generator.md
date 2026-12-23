## 缺少项目生成器时

已有手工字段、Inspector 绑定或项目其他绑定方式且无需迁移时，直接维护现有实现，不安装另一套生成器。只有本次确实需要生成器且项目没有可用工具时，自动将 [assets/UIBindCodeGenerator/](../assets/UIBindCodeGenerator) 中全部 .cs 一起复制到项目合适的 Editor 目录，由目标 Unity 生成 .meta。只在项目没有同名工具时安装；不覆盖既有实现。菜单为 Assets/Generate UICode。

安装后先按项目修改随附主类中的配置，并确认编译：

| 配置 | 用法 |
| --- | --- |
| ViewScriptDirectory | 新页面脚本目录；已有根组件的脚本优先按 MonoScript 的实际路径更新 |
| ItemScriptDirectory | Item 输出目录；生成前检查同名 Item 的既有路径与命名空间，避免复制另一份 |
| ScriptNamespace | 新页面与新 Item 的命名空间；已有脚本保留自己的命名空间 |
| PageBaseTypeName | 指定页面基类的完整类型名；空值才查找 ViewBase，没有时回退 MonoBehaviour |
| PrefixComponentMap | 保留项目组件前缀；go 对应节点自身 GameObject（如 goPanel），随附 btn/txt/input 等只是默认值，tmp 对应 TMP_Text，tmpInput 对应 TMP_InputField，raw 对应 RawImage |

随附版新脚本默认无命名空间；安装时设置 ScriptNamespace 以跟随项目。已有页面/Item 按实际脚本路径更新并保留命名空间。项目要求指定程序集、抽象成员或特定生命周期时，先按项目模板创建可编译的页面/Item，再用生成器更新字段区域。页面基类有抽象成员时随附工具会停止生成，不输出缺少实现的具体类。多候选基类必须配置明确类型，不能用 FrameWork 命名空间优先级覆盖用户选择。
