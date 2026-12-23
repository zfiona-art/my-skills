# C# 编码、排版与组件访问

## File Encoding

Create and save C# source files as **UTF-8 with BOM**. When modifying existing files, preserve their newline style and avoid unrelated formatting changes. Script generators must explicitly emit BOM (for example, C# `new UTF8Encoding(true)`). When creating new `.cs` files with Python, always use `encoding='utf-8-sig'`:

```python
with open(path, 'w', encoding='utf-8-sig') as f:
    f.write(content)
```

## C# Line Breaks and Indentation

Apply these conventions to new or edited Unity C# code and C# emitted by generators:

- Use four spaces per indentation level, not tabs. Indent `#region` / `#endregion` to match the surrounding class members.
- Put opening and closing braces for types, methods, and statement blocks on separate lines (Allman style). Expand multi-statement lambdas and `try` / `catch` / `finally` blocks onto multiple lines.
- Put each statement on its own line; do not combine assignments, calls, or control-flow statements on one line. Keep `for` header separators intact. For a brace-free guard clause, put its `return` or `throw` on the next indented line.
- Separate methods with one blank line, and use blank lines between distinct logical groups within a method.
- Expand substantial object/dictionary initializers to one entry per line. Wrap long argument lists and conditions at natural boundaries with consistent continuation indentation. Keep short literal arrays, simple auto-properties, and short expression-bodied members compact when readable.
- Preserve the existing LF/CRLF convention and UTF-8 BOM. Keep formatting edits within the requested scope; do not reformat unrelated files. For formatting-only work, preserve behavior and use syntax/token comparison when an automated formatter is used.

```csharp
private void RefreshAccount()
{
    if (account == null)
        return;

    var request = new JObject
    {
        ["name"] = account.Name,
        ["email"] = account.Email
    };

    UpdateLabel();
    SaveAccount(request);
}
```

## GameObject Components

When a component must exist, use the project's `GameObjectUtil.GetOrAddComponent<T>()` extension instead of repeating `GetComponent<T>()` + null check + `AddComponent<T>()`:

```csharp
var trigger = go.GetOrAddComponent<EventTrigger>();
```

Locate the existing extension and its namespace first. If the project does not provide a compatible method, automatically add this extension to its appropriate shared utility (create a shared utility class in the project's existing utility directory/namespace when needed). Do not stop at suggesting it or duplicate an existing implementation. Verify the caller can reference its assembly and namespace:

```csharp
public static T GetOrAddComponent<T>(this GameObject go) where T : Component
{
    var component = go.GetComponent<T>();
    if (component == null)
        component = go.AddComponent<T>();
    return component;
}
```

During `OnDestroy` or other teardown, use plain `GetComponent<T>()` or a cached reference to avoid re-adding a component.

