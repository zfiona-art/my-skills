using UnityEngine;

[RequireComponent(typeof(RectTransform))]
[DisallowMultipleComponent]
public class SafeAreaAdapter : MonoBehaviour
{
    [SerializeField] private float upOffset;
    private RectTransform area;
    private float lastTop;
    private int lastHeight;

    private void OnEnable()
    {
        area = (RectTransform)transform;
        Apply(Screen.safeArea.yMax, Screen.height);
    }

    private void Update()
    {
        float top = Screen.safeArea.yMax;
        if (top != lastTop || Screen.height != lastHeight)
            Apply(top, Screen.height);
    }

    private void Apply(float top, int height)
    {
        if (height <= 0)
            return;
        lastTop = top;
        lastHeight = height;
        area.anchorMin = Vector2.zero;
        area.anchorMax = new Vector2(1f, Mathf.Clamp01((top + upOffset) / height));
        area.offsetMin = Vector2.zero;
        area.offsetMax = Vector2.zero;
    }
}
