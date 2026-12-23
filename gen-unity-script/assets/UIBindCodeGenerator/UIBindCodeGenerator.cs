using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor.Compilation;
using System.Text;
using UnityEditor;
using UnityEditor.Callbacks;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// UI绑定代码生成器 - 主入口与流程编排
/// </summary>
public static partial class UIBindCodeGenerator
{
    #region 数据模型

    /// <summary>
    /// 收集结果：包含主脚本节点和 item 节点
    /// </summary>
    public class CollectedNodes
    {
        public List<(string name, Type componentType)> MainNodes = new List<(string name, Type componentType)>();
        public List<ItemNodeInfo> ItemNodes = new List<ItemNodeInfo>();
    }

    /// <summary>
    /// item 节点信息
    /// </summary>
    public class ItemNodeInfo
    {
        public string NodeName;      // 原始节点名，如 "itemShop"
        public string ScriptName;    // 脚本名，如 "ShopItem"
        public List<(string name, Type componentType)> ChildNodes = new List<(string name, Type componentType)>();
    }

    #endregion

    #region 配置与常量

    // Adapt these only when installing the fallback generator in a project without its own generator.
    public static string ViewScriptDirectory = "Assets/Scripts/View";
    public static string ItemScriptDirectory = "Assets/Scripts/View/Item";
    public static string PageBaseTypeName = "";
    public static string ScriptNamespace = "";

    /// <summary>前缀到组件类型的映射表</summary>
    private static readonly Dictionary<string, Type> PrefixComponentMap = new Dictionary<string, Type>
    {
        { "go",     typeof(GameObject) },
        { "btn",    typeof(Button) },
        { "txt",    typeof(Text) },
        { "slider", typeof(Slider) },
        { "input",  typeof(InputField) },
        { "tog",    typeof(Toggle) },
        { "img",    typeof(Image) },
        { "raw",    typeof(RawImage) },
        { "rect",   typeof(RectTransform) },
        { "scroll", typeof(ScrollRect) },

    };

    static UIBindCodeGenerator()
    {
        var spine = GetDerivedTypes<Graphic>()
            .FirstOrDefault(t => t.FullName == "Spine.Unity.SkeletonGraphic");
        if (spine != null)
            PrefixComponentMap.Add("spine", spine);
        var tmpText = GetDerivedTypes<Component>().FirstOrDefault(t => t.FullName == "TMPro.TMP_Text");
        var tmpInput = GetDerivedTypes<Component>().FirstOrDefault(t => t.FullName == "TMPro.TMP_InputField");
        if (tmpText != null)
            PrefixComponentMap.Add("tmp", tmpText);
        if (tmpInput != null)
            PrefixComponentMap.Add("tmpInput", tmpInput);
    }

    private static IEnumerable<Type> GetDerivedTypes<T>()
    {
#if UNITY_2019_2_OR_NEWER
        return TypeCache.GetTypesDerivedFrom<T>();
#else
        return AppDomain.CurrentDomain.GetAssemblies().SelectMany(a =>
        {
            try
            {
                return a.GetTypes();
            }
            catch (System.Reflection.ReflectionTypeLoadException e)
            {
                return e.Types.Where(t => t != null).ToArray();
            }
        }).Where(t => t != typeof(T) && typeof(T).IsAssignableFrom(t));
#endif
    }

    private static Type GetPageBaseType()
    {
        var editorAssemblies = new HashSet<string>(CompilationPipeline.GetAssemblies()
            .Where(a => (a.flags & AssemblyFlags.EditorAssembly) != 0).Select(a => a.name));
        var candidates = GetDerivedTypes<MonoBehaviour>()
            .Where(t => (string.IsNullOrEmpty(PageBaseTypeName) ? t.Name == "ViewBase" : t.FullName == PageBaseTypeName) && t.IsVisible && !t.IsSealed && !t.ContainsGenericParameters
                && !editorAssemblies.Contains(t.Assembly.GetName().Name)).ToArray();
        if (candidates.Length == 0)
        {
            if (!string.IsNullOrEmpty(PageBaseTypeName))
                throw new InvalidOperationException("指定的页面基类不可用: " + PageBaseTypeName);
            return typeof(MonoBehaviour);
        }
        var pageBase = string.IsNullOrEmpty(PageBaseTypeName) ? null : candidates[0];
        if (pageBase == null && candidates.Length > 1)
            throw new InvalidOperationException("多个可用的 ViewBase，请在随附生成器中指定页面基类：" +
                string.Join(", ", candidates.Select(t => t.FullName)));
        pageBase = pageBase ?? candidates[0];
        if (pageBase.GetMethods(System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public
            | System.Reflection.BindingFlags.NonPublic).Any(m => m.IsAbstract))
            throw new InvalidOperationException("页面基类含抽象成员，请先按项目模板创建具体页面脚本: " + pageBase.FullName);
        return pageBase;
    }

    /// <summary>
    /// 根据 item 节点名获取脚本名：itemShop -> ShopItem
    /// </summary>
    private static string GetItemScriptName(string nodeName)
    {
        if (nodeName.StartsWith("item"))
        {
            var namePart = nodeName.Substring(4);
            if (!string.IsNullOrEmpty(namePart))
            {
                return char.ToUpper(namePart[0]) + namePart.Substring(1) + "Item";
            }
        }
        return nodeName + "Item";
    }

    private static string GetItemTypeName(string scriptName, ISet<string> imports)
    {
        var candidates = GetDerivedTypes<MonoBehaviour>().Where(t => t.Name == scriptName).ToArray();
        if (candidates.Length > 1)
            throw new InvalidOperationException("多个同名 Item，请指定项目类型: " + scriptName);
        if (candidates.Length == 1)
            return TypeName(candidates[0], imports);
        if (!string.IsNullOrEmpty(ScriptNamespace))
            imports.Add(ScriptNamespace);
        return scriptName;
    }

    private static string TypeName(Type type, ISet<string> imports)
    {
        if (!string.IsNullOrEmpty(type.Namespace))
            imports.Add(type.Namespace);
        return type.IsNested ? TypeName(type.DeclaringType, imports) + "." + type.Name : type.Name;
    }

    private static string PendingMainUIKey => Application.dataPath + "/UIBindCodeGenerator/PendingMain";
    private static string PendingNodeUIKey => Application.dataPath + "/UIBindCodeGenerator/PendingNode";

    #endregion

    // ───────────────────────────────────────────────
    //  入口
    // ───────────────────────────────────────────────

    [MenuItem("GameObject/Generate UICode", false, 0)]
    [MenuItem("Assets/Generate UICode", false, 0)]
    private static void GenerateMainCode()
    {
        GameObject prefab = Selection.activeObject as GameObject;
        if (prefab == null)
        {
            Debug.LogError("请选择一个 Prefab");
            return;
        }

        var prefabPath = AssetDatabase.GetAssetPath(prefab);
        if (string.IsNullOrEmpty(prefabPath) || !prefabPath.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("请先保存预制体，并在 Project 窗口选择实际 prefab asset。");
        var className      = prefab.name;
        var viewDir        = ViewScriptDirectory;
        var attached = prefab.GetComponents<MonoBehaviour>().FirstOrDefault(c => c && c.GetType().Name == className);
        var mainScriptPath = attached != null ? GetScriptPath(attached.GetType()) : Path.Combine(viewDir, $"{className}.cs");
        if (string.IsNullOrEmpty(mainScriptPath))
            throw new InvalidOperationException("页面脚本不可编辑，请沿用项目生成器。");
        RequireWritableScript(mainScriptPath);
        var isNewScript    = false;

        // ── 生成骨架脚本 ──
        if (!File.Exists(mainScriptPath))
        {
            isNewScript = true;
            if (!Directory.Exists(viewDir))
                Directory.CreateDirectory(viewDir);

            var collected = PrefabAnalyzer.CollectAllNodes(prefab);
            CodeGen.GenerateSkeletonScript(className, mainScriptPath, collected);
            CodeGen.GenerateItemScripts(collected);
            Debug.Log($"生成主体代码: {mainScriptPath}");
        }

        // ── 加载并编译脚本 ──
        var script = AssetDatabase.LoadAssetAtPath<MonoScript>(mainScriptPath);
        if (script == null || script.GetClass() == null)
        {
            // 脚本未编译完成，注册回调等待
            if (isNewScript)
            {
                SetEditorPrefs(PendingMainUIKey, prefab);
                AssetDatabase.Refresh();
            }
            return;
        }

        // 脚本已编译，直接处理
        AttachAndGenerate(prefab, script.GetClass(), attached != null && !isNewScript);
    }

    // ───────────────────────────────────────────────
    //  脚本编译回调
    // ───────────────────────────────────────────────

    [DidReloadScripts]
    private static void OnScriptsReloaded()
    {
        // 处理：首次生成脚本后的编译回调
        var path = EditorPrefs.GetString(PendingMainUIKey, "");
        if (!string.IsNullOrEmpty(path))
        {
            EditorPrefs.DeleteKey(PendingMainUIKey);
            TryHandlePendingMainPrefab(path);
            return;
        }
        
        // 处理：更新脚本后的编译回调
        path = EditorPrefs.GetString(PendingNodeUIKey, "");
        if (!string.IsNullOrEmpty(path))
        {
            EditorPrefs.DeleteKey(PendingNodeUIKey);
            TryHandlePendingNodePrefab(path);
        }
    }

    #region 回调分发

    private static void TryHandlePendingNodePrefab(string path)
    {
        Debug.Log("代码编译完成");
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (prefab == null)
        {
            Debug.LogError($"无法加载 Prefab: {path}");
            return;
        }
        var uiBase = prefab.GetComponents<MonoBehaviour>().FirstOrDefault(c => c && c.GetType().Name == prefab.name);
        if (uiBase == null)
        {
            Debug.LogError($"无法加载页面组件: {prefab.name}");
            return;
        }
        Binding.AutoBindNode(prefab, uiBase);
        // Removed fields still existed when the prefab was renamed before compilation.
        PrefabUtility.SavePrefabAsset(prefab, out bool saved);
        if (!saved)
            throw new IOException("无法更新预制体绑定: " + path);
    }
    
    private static void TryHandlePendingMainPrefab(string path)
    {
        Debug.Log("代码编译完成");
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (prefab == null)
        {
            Debug.LogError($"无法加载 Prefab: {path}");
            return;
        }

        var className      = prefab.name;
        var viewDir        = ViewScriptDirectory;
        var attached = prefab.GetComponents<MonoBehaviour>().FirstOrDefault(c => c && c.GetType().Name == className);
        var mainScriptPath = attached != null ? GetScriptPath(attached.GetType()) : Path.Combine(viewDir, $"{className}.cs");
        if (string.IsNullOrEmpty(mainScriptPath))
            throw new InvalidOperationException("页面脚本不可编辑，请沿用项目生成器。");
        var script = AssetDatabase.LoadAssetAtPath<MonoScript>(mainScriptPath);
        if (script == null)
        {
            Debug.LogError($"无法加载脚本: {mainScriptPath}");
            return;
        }

        var componentType = script.GetClass();
        if (componentType == null)
        {
            Debug.LogError($"脚本 {className} 编译后仍无法获取类型，请检查脚本是否有编译错误");
            return;
        }
        
        AttachAndGenerate(prefab, componentType, false);
    }

    #endregion

    // ───────────────────────────────────────────────
    //  流程编排
    // ───────────────────────────────────────────────

    private static void AttachAndGenerate(GameObject prefab, Type componentType, bool checkUnused)
    {
        var page = prefab.GetComponent(componentType) as MonoBehaviour;
        if (page == null)
        {
            page = prefab.AddComponent(componentType) as MonoBehaviour;
            if (page == null)
                throw new InvalidOperationException($"无法附加页面脚本 {componentType.FullName}");
            EditorUtility.SetDirty(prefab);
            AssetDatabase.SaveAssets();
        }
        if (!CodeGen.GenerateNode(prefab, page, checkUnused))
            Binding.AutoBindNode(prefab, page);
    }

    // ───────────────────────────────────────────────
    //  外部接口
    // ───────────────────────────────────────────────

    /// <summary>
    /// 重新生成组件代码并等待编译完成后自动绑定
    /// </summary>
    public static void ReGenerate(GameObject root, MonoBehaviour uiBase)
    {
        if (!CodeGen.GenerateNode(root, uiBase))
            Binding.AutoBindNode(root, uiBase);
    }
}
