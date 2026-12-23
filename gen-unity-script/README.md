# Unity C# 开发与控件绑定

`$gen-unity-script` 支持通用组件、编辑器生成器、安全区适配和 UGUI 页面逻辑。提供工程路径、目标脚本或预制体，以及预期行为。

## 常见任务

**通用组件**

```text
用 $gen-unity-script 给现有扩展类添加 GetOrAddComponent<T>。
验证已存在组件时复用原实例，缺失时只添加一次。
```

**已有页面绑定**

```text
用 $gen-unity-script 为 ShopView.prefab 绑定商品列表和关闭按钮。
参照 BagView 的数据刷新方式，保留已有业务代码，验证关闭重开后点击只触发一次。
```

## 如何验收

- 普通脚本按 [C# 规范](references/csharp-conventions.md)检查编码、编译和实际行为。新建及修改的 C# 文件使用 UTF-8 BOM，保留已有换行风格。
- 页面任务先确认[控件绑定](references/ui-binding.md)和[生成器](references/generator.md)的职责，保存重载后检查丢失引用、重复绑定和重复生成，再按[交互验收](references/ui-verification.md)测试打开、刷新和销毁。
- 安全区或动态布局变更按[适配要求](references/project-and-dependencies.md)检查相关机型，记录未实测的分辨率。

可直接使用现有预制体。需要制作切图和布局时参见 [gen-unity-prefab](../gen-unity-prefab/README.md)。完整流程见 [SKILL.md](SKILL.md)。
