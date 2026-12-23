# Frame 页面示例

在现有 GameEvent、ViewId 和 ViewPath 注册业务事件、唯一 ID 和实际采集地址。在 ViewRouter.Events 订阅，Receive 中分派。下例依赖这些已注册成员和 UniTask 的 Forget 扩展。

```csharp
case GameEvent.OpenDetails:
    if (message.param != null && message.param.Length > 0 && message.param[0] is string title)
        UIManager.Instance.LoadPopUp(ViewId.Details, new DetailsContext { Title = title }).Forget();
    break;
case GameEvent.CloseDetails:
    UIManager.Instance.CloseView(ViewId.Details);
    break;
```

页面文件和类名一致。通过工具生成 txtTitle 和 btnClose 的序列化字段，以下只列手写部分。

```csharp
using FrameWork.UI;

public sealed class DetailsContext : ViewContextData
{
    public string Title;
}

public class DetailsView : ViewBase
{
    protected override void OnViewAwake()
    {
        base.OnViewAwake();
        btnClose.onClick.AddListener(RequestClose);
    }

    protected override void OnShowView(ViewContextData data)
    {
        base.OnShowView(data);
        txtTitle.text = (data as DetailsContext)?.Title ?? string.Empty;
    }

    private void RequestClose()
    {
        GameEvent.Send(GameEvent.CloseDetails);
    }

    protected override void OnViewDestroy()
    {
        btnClose.onClick.RemoveListener(RequestClose);
        base.OnViewDestroy();
    }
}
```

按钮在实例生命周期绑定一次。需要跟随可见性变化的监听按项目显示与隐藏钩子配对。详见 [Frame 代码](frame-code.md)。
