# Script Migration Reference (Cocos TS/JS to Unity C#)

## 适用范围与项目模式

下面的 View、事件、存储和资源接口来自原迁移项目。先读取同一份项目配置的 `script_conventions`（见 [配置契约](project-mapping.md)），并核对目标项目实际框架、程序集和 API；显式配置优先于示例，其他框架使用等价实现，不引入示例框架。转换器仅记录该配置，不自动转换 TS/JS；下面均为局部迁移模式，不是可直接整文件编译的页面模板。

## Class Declaration

```ts
// Cocos
@property(cc.Node) btnSet: cc.Node = null;
this.btnSet = this.getChild("btnSet");
```
```csharp
// Unity
[SerializeField] private Transform btnSet;
this.btnSet = transform.Find("btnSet");
```

## Lifecycle Methods

| Cocos | Unity |
|---|---|
| `onLoad()` | 普通组件按初始化依赖映射到 `Awake()` / `Start()`；已有 View 框架使用对应初始化钩子（来源项目为 `OnViewAwake()`），不要重复初始化 |
| `start()` | `Start()` |
| `update(dt)` | `Update()` (use `Time.deltaTime`) |
| `onEnable()` | `OnEnable()` |
| `onDisable()` | `OnDisable()` |
| `onDestroy()` | 普通组件 `OnDestroy()`；View 使用项目销毁钩子（来源项目为 `OnViewDestroy()`），按框架顺序调用基类 |

## Button Binding

```ts
// Cocos
this.btnSet.on("click", this.onClickBtnSet, this);
```
```csharp
// Unity
var button = btnSet.GetComponent<Button>();
button.onClick.AddListener(OnClickBtnSet);
```

事件注册与解绑按目标生命周期成对处理；来源项目 View 在 `OnViewAwake()` 注册、`OnViewDestroy()` 移除，并用 `CloseView()` 关闭。先确认目标框架是否自动播放按钮音效，已有自动播放时回调不重复播放。固定控件引用优先保留或完成编辑器序列化绑定；`transform.Find()` 示例仅作初始化/动态节点查找映射，不用于每帧或每次刷新重复查找。

## Tween Animations

```ts
// Cocos
cc.tween(this.node).to(1.2, {x: maxX}).start();
```
```csharp
// Unity (DOTween)
this.transform.DOLocalMoveX(maxX, 1.2f);
```

Cocos `node.x` 属于父节点本地坐标，因此对应 `DOLocalMoveX`；源逻辑确实使用世界坐标时才用 `DOMoveX`。同时迁移回调、循环、缓动、停止/销毁行为，沿用目标项目的 Tween 生命周期管理。

## Common API Mapping

| Cocos | Unity |
|---|---|
| `@ccclass` class | 普通组件 `MonoBehaviour`；页面沿用项目现有基类 |
| `cc.Component` / `cc.Node` | `MonoBehaviour` + `Transform` |
| `cc.Sprite` | `UnityEngine.UI.Image` |
| `cc.Label` | `UnityEngine.UI.Text` |
| `cc.Button` | `UnityEngine.UI.Button` |
| `cc.Tween` / `cc.tween()` | `DOTween` (`DG.Tweening`) |
| `cc.Graphics` | `LineRenderer` / Custom Mesh |
| `cc.Node.on('click')` | `Button.onClick.AddListener()` |
| `cc.instantiate()` | `Instantiate(prefab)` |
| `cc.find(path)` | `transform.Find(path)` |
| `cc.Vec2` | `UnityEngine.Vector2` |
| `cc.Color` | `UnityEngine.Color` |
| `cc.Event.EventTouch` | `UnityEngine.EventSystems` |
| `cc.macro.REPEAT_FOREVER` | `InvokeRepeating` / Coroutine |

## Event System

事件发布者和订阅者使用同一组 `GameEvent` 常量；确认目标事件签名和 payload，不能只改方法名而丢失参数或重复订阅。

| Cocos (EventMgr) | Unity (MessageManager) |
|---|---|
| `EventMgr.dispatch("EVENT_NAME", data)` | `MessageManager.Instance.SendMessage("EVENT_NAME", data)` |
| `EventMgr.addEventListener("EVENT", handler, context)` | `MessageManager.Instance.RegisterMessage("EVENT", handler)` |
| `EventMgr.removeEventListener("EVENT", handler, context)` | `MessageManager.Instance.RemoveMessageListener("EVENT", handler)` |

## Storage & Models

| Cocos (TS) | Unity (C#) |
|---|---|
| `LocalStorageMgr.getStringValue(key, default)` | `CustomPrefesUtil` 对应读取接口 |
| `LocalStorageMgr.setStringValue(key, value)` | `CustomPrefesUtil` 对应写入接口 |
| `LocalStorageMgr.getObject(key)` | `CustomPrefesUtil` + `JsonUtility.FromJson<T>()` |
| `JSON.stringify(obj)` / `JSON.parse(str)` | `JsonUtility.ToJson(obj)` / `JsonUtility.FromJson<T>(str)` |

来源项目使用 `CustomPrefesUtil`，不绕开它直接写 `PlayerPrefs`；其他项目继续使用其现有持久化层。核对 JSON 数据形状与序列化器支持，`JsonUtility` 不是所有 JS 对象/字典的直接替代；保持默认值、字段名和已有存档可读性。

### Model 层迁移

逐项迁移源 Model 的状态字段、默认值、配置引用、初始化/单例顺序、对外方法与调用方；明确 TS `number`、空值、数组/字典和枚举在 C# 中的具体类型。对齐加载、修改、保存和事件发布的先后顺序，不把事件写入 View 代替 Model，也不凭空添加业务行为。用同一输入验证初始状态、状态变化、存档重载和事件数据一致。

## Project Conventions

- 保留已有 Prefab 节点名；只有明确要求时才重命名。绑定代码应匹配实际层级，并在 `BindComponents()` 中使用 `?.` 保护可选节点。
- YooAsset 地址采用“父目录名_文件名”，例如 `Textures_icon_prop01`、`Sound_win`、`UI_PropView`。不要改用 `Resources.Load`。
- 项目异步代码使用 UniTask。`YooAssets.LoadAssetAsync<T>` 通过 `await handle.ToUniTask()` 等待；明确无需等待的 UniTask 调用以 `.Forget()` 结束。
- View 参数从 `OnShowView(ViewContextData data)` 的 `parameters` 数组读取。来源项目的 `ViewContextData` 构造函数最多传递三个参数；目标项目按实际签名处理，并检查空值、参数数量和类型。
- 文本必须在目标分辨率和安全区内检查，不能溢出或与相邻 UI 重叠。
