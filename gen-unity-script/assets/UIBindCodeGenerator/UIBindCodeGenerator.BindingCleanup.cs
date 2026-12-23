using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEngine;

public static partial class UIBindCodeGenerator
{
    // Plan changes first. No prefab edits until all View and Item regions have been validated.
    private sealed class BindingCleanup
    {
        private readonly GameObject root;
        private readonly Dictionary<Transform, string> renames = new Dictionary<Transform, string>();
        private readonly HashSet<string> names = new HashSet<string>(StringComparer.Ordinal);

        public BindingCleanup(GameObject root)
        {
            this.root = root;
        }

        public void Filter(MonoBehaviour page, CollectedNodes collected)
        {
            foreach (var node in root.GetComponentsInChildren<Transform>(true))
                names.Add(node.name);

            FilterScope(page, collected.MainNodes);
            foreach (var item in collected.ItemNodes)
            {
                var node = FindChildByFieldName(root.transform, item.NodeName);
                var owner = node.GetComponents<MonoBehaviour>()
                    .FirstOrDefault(c => c && c.GetType().Name == item.ScriptName);
                if (owner != null)
                    FilterScope(owner, item.ChildNodes);
            }
        }

        private void FilterScope(MonoBehaviour owner, List<(string name, Type componentType)> nodes)
        {
            var type = owner.GetType();
            var path = GetScriptPath(type);
            RequireWritableScript(path);
            string source = File.ReadAllText(path);
            string business = CodeGen.ReplaceRegion(source, "", type.Name, out string region);
            if (region.Length == 0)
                return;
            var identifiers = ReadIdentifiers(type, path, business);

            // Only fields already in the generated region qualify. Leave new bindings for first use.
            var generated = new HashSet<string>();
            foreach (Match match in Regex.Matches(region, @"(?m)^[ \t]*\[SerializeField\]\s+private\s+[\w.:]+\s+(\w+)\s*;"))
                generated.Add(match.Groups[1].Value);

            nodes.RemoveAll(node =>
            {
                if (!generated.Contains(node.name) || identifiers.Contains(node.name))
                    return false;

                var target = FindChildByFieldName(owner.transform, node.name);
                if (!target || HasOtherReference(owner, target) || HasAnimationPath(target))
                    return false;

                string prefix = PrefixComponentMap.Keys.OrderByDescending(key => key.Length)
                    .First(key => node.name.StartsWith(key, StringComparison.Ordinal));
                string stem = node.name.Substring(prefix.Length).TrimStart('_');
                if (stem.Length == 0 || !char.IsLetter(stem[0]))
                    stem = "Node" + stem;
                stem = char.ToUpperInvariant(stem[0]) + stem.Substring(1);
                string next = stem;
                for (int suffix = 2; !names.Add(next); suffix++)
                    next = stem + suffix;
                renames.Add(target, next);
                return true;
            });
        }

        private static HashSet<string> ReadIdentifiers(Type type, string path, string business)
        {
            var result = new HashSet<string>(StringComparer.Ordinal);
            AddIdentifiers(result, business);
            string declaration = @"\bpartial\s+class\s+@?" + Regex.Escape(type.Name) + @"\b";
            if (!Regex.IsMatch(business, declaration))
                return result;

            // Partial files can have arbitrary names. Include inactive platform branches as well.
            var assembly = CompilationPipeline.GetAssemblies().Single(a => a.name == type.Assembly.GetName().Name);
            foreach (string file in assembly.sourceFiles)
            {
                if (Path.GetFullPath(file) == Path.GetFullPath(path))
                    continue;
                string part = File.ReadAllText(file);
                if (Regex.IsMatch(part, declaration))
                    AddIdentifiers(result, part);
            }
            return result;
        }

        private static void AddIdentifiers(HashSet<string> result, string code)
        {
            // Ignore comments and ordinary text. Keep explicit name/path lookups and interpolation.
            string masked = Regex.Replace(code,
                @"//[^\r\n]*|/\*[\s\S]*?\*/|@""(?:""""|[^""])*""|""(?:\\.|[^""\\])*""|'(?:\\.|[^'\\])*'",
                match =>
                {
                    if (match.Value.StartsWith("/"))
                        return " ";
                    if (match.Index > 0 && code[match.Index - 1] == '$')
                        return match.Value;
                    string before = code.Substring(Math.Max(0, match.Index - 100), Math.Min(100, match.Index));
                    return Regex.IsMatch(before, @"\b(Find\w*|GetField|GetMember|PropertyToID)\s*\(\s*$")
                        ? match.Value : " ";
                });
            foreach (Match token in Regex.Matches(masked, @"\w+"))
                result.Add(token.Value);
        }

        private bool HasOtherReference(MonoBehaviour owner, Transform target)
        {
            foreach (var other in root.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (!other || other == owner)
                    continue;
                var field = new SerializedObject(other).FindProperty(target.name);
                if (field == null || field.propertyType != SerializedPropertyType.ObjectReference)
                    continue;
                var value = field.objectReferenceValue;
                if (value == target.gameObject || value is Component component && component.transform == target)
                    return true;
            }
            return false;
        }

        private bool HasAnimationPath(Transform target)
        {
            for (var parent = target.parent; parent != null; parent = parent.parent)
            {
                foreach (var clip in AnimationUtility.GetAnimationClips(parent.gameObject))
                {
                    if (AnimationUtility.GetCurveBindings(clip).Concat(AnimationUtility.GetObjectReferenceCurveBindings(clip))
                        .Any(binding => binding.path.Split('/').Contains(target.name)))
                        return true;
                }
            }
            return false;
        }

        public void Save()
        {
            if (renames.Count == 0)
                return;
            string path = AssetDatabase.GetAssetPath(root);
            if (!PrefabUtility.IsPartOfPrefabAsset(root) || !AssetDatabase.IsOpenForEdit(path))
                throw new InvalidOperationException("无法保存预制体绑定清理: " + path);

            foreach (var change in renames)
            {
                Debug.Log($"清理未使用的 UI 绑定: {path} / {change.Key.name} → {change.Value}", root);
                change.Key.name = change.Value;
                EditorUtility.SetDirty(change.Key.gameObject);
            }
            PrefabUtility.SavePrefabAsset(root, out bool saved);
            if (!saved)
                throw new IOException("无法保存预制体: " + path);
        }
    }
}
