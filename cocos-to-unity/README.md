# Cocos Creator 迁移到 Unity

用 `$cocos-to-unity` 迁移 JSON 预制体、TS/JS 脚本，或将两者一起迁移。预制体有转换工具，脚本需要结合目标工程的生命周期、资源接口和事件系统逐项改写。

## 准备与调用

提供 Cocos 版本、源文件、带 `.meta` 的贴图目录和目标 Unity 工程。联合迁移时再给出一个已有页面作为框架示例。

```text
用 $cocos-to-unity 把 Cocos/assets/Shop.prefab 和 Shop.ts 迁到 Unity 项目 Client。
参照 Client 中的 BagView，先转换这一页，检查商品图片、价格刷新和重复打开后的按钮回调。
```

## 先预检一个预制体

复制[配置样例](assets/project-mapping.example.json)，按[映射说明](references/project-mapping.md)填写组件、字体和资源路径。在技能目录中运行以下示例，替换其中的路径。

```powershell
python scripts/convert_prefabs.py --input D:/Cocos/assets/Shop.prefab --output D:/Client/Assets/UI/Shop.prefab --cocos-sprites D:/Cocos/assets --unity-textures D:/Client/Assets/Textures --config D:/Work/mapping.json --dry-run
```

遇到未知组件时先查[组件映射](references/component-mapping.md)。确认诊断结果后去掉 `--dry-run` 执行转换。批量用法见[预制体迁移](references/prefab-migration.md)。

## 验收

在 Unity 中重载预制体，核对层级、坐标、图片、字体和九宫格。涉及[脚本迁移](references/script-migration.md)时，再检查编译、绑定、事件解绑及页面重开。交付时列明源文件和目标文件的对应关系、未支持的组件及未实测项。详见 [SKILL.md](SKILL.md)。
