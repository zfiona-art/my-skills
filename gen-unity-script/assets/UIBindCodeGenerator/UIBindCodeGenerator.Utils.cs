using System;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// UI绑定代码生成器 - 通用工具方法
/// </summary>
public static partial class UIBindCodeGenerator
{
    // ───────────────────────────────────────────────
    //  Transform 查找
    // ───────────────────────────────────────────────

    /// <summary>
    /// 按生成字段时的作用域查找，页面持有所有 Item 根，普通字段只在当前作用域内查找。
    /// </summary>
    private static Transform FindChildByFieldName(Transform root, string fieldName)
    {
        if (fieldName.StartsWith("item", System.StringComparison.Ordinal))
        {
            foreach (var node in root.GetComponentsInChildren<Transform>(true))
                if (node != root && node.name == fieldName)
                    return node;
            return null;
        }

        foreach (Transform child in root)
        {
            if (child.name.StartsWith("item", System.StringComparison.Ordinal))
                continue;
            if (child.name == fieldName)
                return child;
            var nested = FindChildByFieldName(child, fieldName);
            if (nested != null)
                return nested;
        }
        return null;
    }

    /// <summary>
    /// 缓存prefab的路径
    /// </summary>
    private static void SetEditorPrefs(string key, GameObject prefab)
    {
        var path = AssetDatabase.GetAssetPath(prefab);
        if (string.IsNullOrEmpty(path) || !path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("需要实际 prefab asset 路径，不能猜测项目资源目录。");
        Debug.Log("缓存prefab路径:" + path);
        EditorPrefs.SetString(key, path);
    }

    /// <summary>
    /// 通过反射类型查找对应的 MonoScript 文件路径
    /// </summary>
    private static void RequireWritableScript(string path)
    {
        if (string.IsNullOrEmpty(path))
            throw new InvalidOperationException("脚本不在可编辑的 Assets 目录，请使用项目工具。");
        string full = Path.GetFullPath(path);
        string assets = Path.GetFullPath(Application.dataPath) + Path.DirectorySeparatorChar;
        if (!full.StartsWith(assets, StringComparison.Ordinal) || !path.EndsWith(".cs", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("脚本不在可编辑的 Assets 目录: " + path);
    }

    private static string GetScriptPath(System.Type type)
    {
        string[] guids = AssetDatabase.FindAssets($"{type.Name} t:MonoScript");

        foreach (string guid in guids)
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            MonoScript script = AssetDatabase.LoadAssetAtPath<MonoScript>(path);

            if (script != null && script.GetClass() == type)
                return path;
        }

        return null;
    }
}
