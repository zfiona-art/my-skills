using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEngine;

public static class PrefabBindingAudit
{
    [MenuItem("Assets/Prefab UI/Audit Prefab Bindings")]
    public static void AuditSelection()
    {
        var paths = new SortedSet<string>(StringComparer.Ordinal);
        foreach (var asset in Selection.objects)
        {
            var path = AssetDatabase.GetAssetPath(asset);
            if (AssetDatabase.IsValidFolder(path))
            {
                foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { path }))
                {
                    var candidate = AssetDatabase.GUIDToAssetPath(guid);
                    if (candidate.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
                        paths.Add(candidate);
                }
            }
            else if (path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
                paths.Add(path);
        }
        if (paths.Count == 0)
            throw new InvalidOperationException("请在 Project 窗口选择 UI 预制体或其目录。");

        var map = ReadMap();
        foreach (var path in paths)
        {
            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var findings = Check(root, map);
                string fileName = Path.GetFileNameWithoutExtension(path);
                if (fileName != root.name)
                    findings.Add("根节点命名 " + PathOf(root.transform) + " 期望 " + fileName);
                if (findings.Count == 0)
                    Debug.Log(path + "  PASS");
                else
                    Debug.LogError(path + "\n" + string.Join("\n", findings));
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }
    }

    public static IDictionary<string, Type> ReadMap()
    {
        var generators = AppDomain.CurrentDomain.GetAssemblies().SelectMany(a =>
        {
            try
            {
                return a.GetTypes();
            }
            catch (ReflectionTypeLoadException e)
            {
                return e.Types.Where(t => t != null).ToArray();
            }
        }).Where(t => t.Name == "UIBindCodeGenerator").Distinct().ToArray();
        if (generators.Length != 1)
            throw new InvalidOperationException("需要唯一的 UIBindCodeGenerator，请检查目标项目与编译状态。");

        const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static;
        var type = generators[0];
        var value = type.GetField("PrefixComponentMap", flags)?.GetValue(null)
            ?? type.GetProperty("PrefixComponentMap", flags)?.GetValue(null);
        var map = value as IDictionary<string, Type>;
        if (map == null || map.Count == 0 || map.Any(p => string.IsNullOrEmpty(p.Key)
            || p.Value == null || (p.Value != typeof(GameObject) && !typeof(Component).IsAssignableFrom(p.Value))))
            throw new InvalidOperationException("无法读取目标项目的 PrefixComponentMap（组件类型字典）。");
        return map;
    }

    // Public for running against an isolated prefab instance or an in-memory test fixture.
    public static List<string> Check(GameObject root, IDictionary<string, Type> map)
    {
        var issues = new List<string>();
        var nodes = root.GetComponentsInChildren<Transform>(true);
        var view = root.GetComponents<MonoBehaviour>().FirstOrDefault(b => b && b.GetType().Name == root.name);
        if (!view)
            issues.Add("缺主脚本 " + PathOf(root.transform) + " 应挂 " + root.name);

        var owners = new Dictionary<Transform, Transform>();
        var groups = new Dictionary<Transform, List<Transform>>();
        var claimed = new HashSet<Component>();
        foreach (var node in nodes)
        {
            var scope = node == root.transform || IsItem(node) ? node : owners[node.parent];
            owners.Add(node, scope);
            // The generator collects all item fields on the page, including nested item roots.
            var fieldOwner = IsItem(node) ? root.transform : scope;
            if (!groups.ContainsKey(fieldOwner))
                groups[fieldOwner] = new List<Transform>();
            if (node != root.transform)
                groups[fieldOwner].Add(node);
            if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(node.gameObject) != 0)
                issues.Add("缺脚本 " + PathOf(node));
        }

        foreach (var node in nodes)
        {
            foreach (var script in node.GetComponents<MonoBehaviour>())
            {
                if (!script)
                    continue;
                var scope = owners[node];
                var scriptType = script.GetType();
                // Mapped UI components are binding targets. Their internal asset references
                // (for example Spine skeleton data) belong to the component's own inspector.
                if (script != view && (map.Values.Contains(scriptType) || script is UnityEngine.UI.Graphic))
                    continue;
                // View, Item and any project helper on the prefab with direct serialized UI fields.
                var source = AssetDatabase.GetAssetPath(MonoScript.FromMonoBehaviour(script));
                if (script != view && !source.StartsWith("Assets/", StringComparison.Ordinal)
                    && !(IsItem(node) && scriptType.Name == ItemType(node.name)))
                    continue;
                var candidates = groups.TryGetValue(scope, out var entries) ? entries : new List<Transform>();
                var scriptObject = new SerializedObject(script);
                foreach (var field in Fields(scriptType))
                {
                    if (!typeof(UnityEngine.Object).IsAssignableFrom(field.FieldType))
                        continue;
                    var property = scriptObject.FindProperty(field.Name);
                    if (property == null || property.propertyType != SerializedPropertyType.ObjectReference)
                        continue;
                    var actual = property.objectReferenceValue;
                    var prefix = Prefix(field.Name, map);
                    bool item = field.Name.StartsWith("item", StringComparison.Ordinal);
                    bool mapped = field.FieldType != typeof(GameObject) && map.Values.Contains(field.FieldType);
                    if (!item && prefix == null && !mapped)
                        continue;
                    var label = PathOf(node) + " " + scriptType.Name + "." + field.Name;
                    var expected = candidates.Where(t => t.name == field.Name).ToArray();
                    var expectedPath = expected.Length == 0 ? "（该作用域无同名节点）"
                        : string.Join(", ", expected.Select(PathOf));
                    if (!actual)
                        issues.Add("漏绑 " + label + " 期望 " + expectedPath);
                    if (mapped && (prefix == null || map[prefix] != field.FieldType))
                        issues.Add("字段命名 " + label + " 类型 " + field.FieldType.Name + " 实际 " + Describe(actual));
                    if (prefix != null && map[prefix] != field.FieldType)
                        issues.Add("字段类型 " + label + " 期望 " + map[prefix].Name + " 实际 " + field.FieldType.Name);
                    var target = actual is GameObject gameObject ? gameObject.transform : actual as Component;
                    bool ownsScope = scope == root.transform || (node == scope && scriptType.Name == ItemType(scope.name));
                    if (target && ownsScope && expected.Contains(target.transform) &&
                        (item ? script == view && target.GetType().Name == ItemType(field.Name)
                              : prefix != null && map[prefix] == field.FieldType))
                        claimed.Add(target);
                    else if (actual)
                        issues.Add("错绑 " + label + " 期望 " + expectedPath + " 实际 " + Describe(actual));
                }
            }
        }

        foreach (var pair in groups)
        {
            var named = pair.Value.Where(t => IsItem(t) || Prefix(t.name, map) != null);
            foreach (var group in named.GroupBy(t => t.name))
            {
                if (group.Count() > 1)
                    issues.Add("作用域内重名 " + string.Join(", ", group.Select(PathOf)));
                foreach (var node in group)
                {
                    bool item = IsItem(node);
                    string prefix = item ? "item" : Prefix(node.name, map);
                    string suffix = node.name.Substring(prefix.Length);
                    if (suffix.Length == 0 || !char.IsUpper(suffix[0]) || !suffix.All(char.IsLetterOrDigit))
                        issues.Add("节点命名 " + PathOf(node) + " 期望 " + prefix + " + PascalCase");
                    Component component = item
                        ? node.GetComponents<MonoBehaviour>().FirstOrDefault(b => b && b.GetType().Name == ItemType(node.name))
                        : map[prefix] == typeof(GameObject) ? node : node.GetComponent(map[prefix]);
                    if (!component)
                        issues.Add("缺组件 " + PathOf(node) + " 期望 " + (item ? ItemType(node.name) : map[prefix].Name));
                    else if (!claimed.Contains(component))
                        issues.Add("节点漏绑 " + PathOf(node) + " 所属 " + PathOf(pair.Key) + " 期望字段 " + node.name);
                }
            }
        }
        return issues;
    }

    private static IEnumerable<FieldInfo> Fields(Type type)
    {
        const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;
        for (; type != null && type != typeof(MonoBehaviour); type = type.BaseType)
        {
            foreach (var field in type.GetFields(flags))
                if (!Attribute.IsDefined(field, typeof(NonSerializedAttribute)) && (field.IsPublic || field.IsDefined(typeof(SerializeField), false)))
                    yield return field;
        }
    }

    private static string Prefix(string name, IDictionary<string, Type> map)
    {
        return map.Keys.OrderByDescending(key => key.Length).FirstOrDefault(key => name.StartsWith(key, StringComparison.Ordinal));
    }

    private static bool IsItem(Transform node) => node.name.StartsWith("item", StringComparison.Ordinal);

    private static string ItemType(string name)
    {
        return name.Length == 4 ? "itemItem" : char.ToUpperInvariant(name[4]) + name.Substring(5) + "Item";
    }

    private static string Describe(UnityEngine.Object value)
    {
        if (value is GameObject gameObject)
            return PathOf(gameObject.transform) + " (GameObject)";
        if (value is Component component)
            return PathOf(component.transform) + " (" + component.GetType().Name + ")";
        return value ? value.name + " [" + AssetDatabase.GetAssetPath(value) + "]" : "<空>";
    }

    private static string PathOf(Transform node)
    {
        var names = new Stack<string>();
        for (; node != null; node = node.parent)
            names.Push(node.name + "[" + node.GetSiblingIndex() + "]");
        return string.Join("/", names);
    }
}
