using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// UI绑定代码生成器 - 代码生成模块
/// </summary>
public static partial class UIBindCodeGenerator
{
    /// <summary>
    /// 代码生成器：负责生成和更新 UI 脚本中的字段声明
    /// </summary>
    private static class CodeGen
    {
        // ───────────────────────────────────────────────
        //  骨架脚本生成
        // ───────────────────────────────────────────────

        /// <summary>
        /// 为全新脚本生成骨架代码（含字段声明）
        /// </summary>
        public static void GenerateSkeletonScript(
            string className,
            string scriptPath,
            CollectedNodes collected)
        {
            var imports = new SortedSet<string>(StringComparer.Ordinal);
            string baseName = TypeName(GetPageBaseType(), imports);
            string region = BuildRegionBlock(collected, imports);
            string source = BuildSkeleton(className, baseName, region, imports);
            File.WriteAllText(scriptPath, source, new UTF8Encoding(true));
        }

        // ───────────────────────────────────────────────
        //  Item 脚本生成
        // ───────────────────────────────────────────────

        /// <summary>
        /// 为 item 节点生成独立脚本，支持增量更新 region
        /// </summary>
        public static bool GenerateItemScripts(CollectedNodes collected)
        {
            var changes = new Dictionary<string, string>();
            CollectItemChanges(collected, changes);
            WriteChanges(changes);
            return changes.Count != 0;
        }

        private static void WriteChanges(Dictionary<string, string> changes)
        {
            foreach (var change in changes)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(change.Key));
                File.WriteAllText(change.Key, change.Value, new UTF8Encoding(true));
                Debug.Log("生成 UI 脚本: " + change.Key);
            }
        }

        private static void CollectItemChanges(CollectedNodes collected, Dictionary<string, string> changes)
        {
            var itemDir = ItemScriptDirectory;

            foreach (var item in collected.ItemNodes)
            {
                var existingTypes = GetDerivedTypes<MonoBehaviour>().Where(t => t.Name == item.ScriptName).ToArray();
                if (existingTypes.Length > 1)
                    throw new InvalidOperationException("多个同名 Item，请使用项目生成器或指定唯一类型: " + item.ScriptName);
                var scriptPath = existingTypes.Length == 1 ? GetScriptPath(existingTypes[0])
                    : Path.Combine(itemDir, $"{item.ScriptName}.cs");
                RequireWritableScript(scriptPath);

                var imports = new SortedSet<string>(StringComparer.Ordinal);
                var child = new CollectedNodes { MainNodes = item.ChildNodes };
                string regionBlock = BuildRegionBlock(child, imports);

                // 脚本已存在则增量更新，否则生成骨架
                string finalContent;
                if (File.Exists(scriptPath))
                {
                    var existingContent = File.ReadAllText(scriptPath, Encoding.UTF8);
                    finalContent = InjectRegionBlock(existingContent, regionBlock, item.ScriptName);
                    finalContent = AddImports(finalContent, imports);
                    if (finalContent == existingContent)
                        continue; // 无变化，跳过
                }
                else
                {
                    finalContent = BuildSkeleton(item.ScriptName, nameof(MonoBehaviour), regionBlock, imports);
                }

                changes.Add(scriptPath, finalContent);
            }
        }

        private static string BuildSkeleton(string className, string baseName, string region, ISet<string> imports)
        {
            var sb = new StringBuilder();
            sb.AppendLine($"public class {className} : {baseName}");
            sb.AppendLine("{");
            sb.AppendLine(region);
            sb.AppendLine("}");
            return AddImports(WrapNamespace(sb.ToString()), imports);
        }

        private static string AddImports(string source, ISet<string> imports)
        {
            string newline = source.Contains("\r\n") ? "\r\n" : "\n";
            var missing = new StringBuilder();
            foreach (string ns in imports)
            {
                string pattern = @"(?m)^[ \t]*using[ \t]+" + Regex.Escape(ns) + @"[ \t]*;";
                if (!Regex.IsMatch(source, pattern))
                    missing.Append("using ").Append(ns).Append(';').Append(newline);
            }
            if (missing.Length == 0)
                return source;

            // Keep file headers, #define directives and existing imports in place.
            var first = Regex.Match(source, @"(?m)^using[ \t]+");
            if (first.Success)
                return source.Insert(first.Index, missing.ToString());

            var header = Regex.Match(source, @"\A(?:[ \t]*(?://[^\r\n]*|/\*[\s\S]*?\*/|#(?:define|undef|nullable|pragma)\b[^\r\n]*)?\r?\n)*");
            return source.Insert(header.Length, missing.Append(newline).ToString());
        }

        // ───────────────────────────────────────────────
        //  节点代码生成
        // ───────────────────────────────────────────────

        /// <summary>
        /// 生成或更新已有脚本的字段声明区域，返回是否有实际变化
        /// </summary>
        public static bool GenerateNode(GameObject root, MonoBehaviour uiBase, bool checkUnused = true)
        {
            var type = uiBase.GetType();

            var collected = PrefabAnalyzer.CollectAllNodes(root);
            var cleanup = new BindingCleanup(root);
            if (checkUnused)
                cleanup.Filter(uiBase, collected);
            var imports = new SortedSet<string>(StringComparer.Ordinal);
            var generatedBlock = BuildRegionBlock(collected, imports);

            var scriptPath = GetScriptPath(type);
            if (string.IsNullOrEmpty(scriptPath))
            {
                throw new InvalidOperationException($"找不到可编辑脚本路径: {type.FullName}");
            }

            RequireWritableScript(scriptPath);
            var originalContent = File.ReadAllText(scriptPath, Encoding.UTF8);
            var scriptContent = InjectRegionBlock(originalContent, generatedBlock, type.Name);
            scriptContent = AddImports(scriptContent, imports);
            var changes = new Dictionary<string, string>();
            CollectItemChanges(collected, changes);

            // 比较新旧内容，无变化则直接返回
            var mainScriptChanged = scriptContent != originalContent;
            if (!mainScriptChanged && changes.Count == 0)
            {
                Debug.Log($"脚本无变化，跳过生成: {scriptPath}");
                return false;
            }
            if (mainScriptChanged)
                changes.Add(scriptPath, scriptContent);

            cleanup.Save();
            WriteChanges(changes);
            
            // 脚本内容已变更，标记等待编译完成后 AutoBind
            SetEditorPrefs(PendingNodeUIKey, root);
            AssetDatabase.Refresh();
            return true;
        }

        // ───────────────────────────────────────────────
        //  内部构建
        // ───────────────────────────────────────────────

        /// <summary>
        /// 构建 #region 代码块
        /// </summary>
        private static string BuildRegionBlock(CollectedNodes collected, ISet<string> imports)
        {
            imports.Add(nameof(UnityEngine));
            var sb = new StringBuilder();
            sb.AppendLine("    #region AutoGenerated UI Bindings");
            sb.AppendLine();

            // 普通字段
            foreach (var (name, compType) in collected.MainNodes)
            {
                sb.AppendLine($"    [SerializeField] private {TypeName(compType, imports)} {name};");
            }

            // item 字段
            foreach (var item in collected.ItemNodes)
            {
                sb.AppendLine($"    [SerializeField] private {GetItemTypeName(item.ScriptName, imports)} {item.NodeName};");
            }

            sb.AppendLine();
            sb.Append("    #endregion");
            return sb.ToString();
        }

        /// <summary>
        /// 将生成的代码块注入到脚本中
        /// </summary>
        private static string WrapNamespace(string source)
        {
            if (string.IsNullOrEmpty(ScriptNamespace))
                return source;
            string newline = Environment.NewLine;
            return "namespace " + ScriptNamespace + newline + "{" + newline
                + string.Join(newline, source.Split(new[] { newline }, StringSplitOptions.None)
                    .Select(line => line.Length == 0 ? line : "    " + line).ToArray())
                + newline + "}" + newline;
        }

        internal static string InjectRegionBlock(string source, string block, string className)
        {
            return ReplaceRegion(source, block, className, out _);
        }

        internal static string ReplaceRegion(string source, string block, string className, out string previous)
        {
            previous = "";
            // Avoid guessing for syntax that this small source editor cannot tokenize reliably.
            if (source.Contains("$\"") || source.Contains("$@\"") || source.Contains("@$\"") || source.Contains("\"\"\""))
                throw new InvalidOperationException("含插值或原始字符串的脚本请使用项目生成器或语法树更新，未写入文件。");
            string masked = Regex.Replace(source,
                @"//[^\r\n]*|/\*[\s\S]*?\*/|@""(?:""""|[^""])*""|""(?:\\.|[^""\\])*""|'(?:\\.|[^'\\])*'",
                m => Regex.Replace(m.Value, @"[^\r\n]", " "));
            var classes = Regex.Matches(masked, @"\bclass\s+@?" + Regex.Escape(className) + @"\b[^{};]*\{");
            if (classes.Count != 1)
                throw new InvalidOperationException("无法唯一定位目标类 " + className + "，未写入文件。");
            int open = classes[0].Index + classes[0].Length - 1;
            int depth = 1;
            int close = open + 1;
            for (; close < masked.Length && depth > 0; close++)
            {
                if (masked[close] == '{')
                    depth++;
                else if (masked[close] == '}')
                    depth--;
            }
            if (depth != 0)
                throw new InvalidOperationException("目标类括号不完整，未写入文件。");
            string newline = source.Contains("\r\n") ? "\r\n" : "\n";
            block = block.Replace("\r\n", "\n").Replace("\r", "\n").Replace("\n", newline);
            int classLineStart = source.LastIndexOf('\n', classes[0].Index) + 1;
            string classIndent = Regex.Match(source.Substring(classLineStart), @"^[ \t]*").Value;
            block = string.Join(newline, block.Split(new[] { newline }, StringSplitOptions.None)
                .Select(line => line.Length == 0 ? line : classIndent + line).ToArray());
            string body = masked.Substring(open + 1, close - open - 2);
            var starts = Regex.Matches(body, @"(?m)^[ \t]*#region[ \t]+AutoGenerated UI Bindings[ \t]*\r?$");
            if (starts.Count > 1)
                throw new InvalidOperationException("重复的生成区域，未写入文件。");
            if (starts.Count == 0)
                return source.Insert(open + 1, newline + block + newline);
            int begin = open + 1 + starts[0].Index;
            int regionDepth = 1;
            int afterStart = starts[0].Index + starts[0].Length;
            foreach (Match directive in Regex.Matches(body.Substring(afterStart), @"(?m)^[ \t]*#(region|endregion)\b[^\r\n]*"))
            {
                regionDepth += directive.Groups[1].Value == "region" ? 1 : -1;
                if (regionDepth == 0)
                {
                    int end = open + 1 + afterStart + directive.Index + directive.Length;
                    string prefix = masked.Substring(open + 1, begin - open - 1);
                    int memberDepth = 0;
                    foreach (char character in prefix)
                    {
                        if (character == '{')
                            memberDepth++;
                        else if (character == '}')
                            memberDepth--;
                    }
                    if (memberDepth != 0)
                        throw new InvalidOperationException("生成区域不在目标类的直接成员作用域，未写入文件。");

                    previous = masked.Substring(begin, end - begin);
                    if (string.IsNullOrWhiteSpace(source.Substring(open + 1, begin - open - 1)))
                        return source.Substring(0, begin) + block + source.Substring(end);

                    if (Regex.IsMatch(prefix, @"(?m)^[ \t]*#"))
                        throw new InvalidOperationException("生成区域之前含预处理指令，请使用项目工具或语法树调整顺序，未写入文件。");

                    // Move the whole generated region, leaving other members in their original order.
                    int removeEnd = end;
                    if (source.Substring(removeEnd).StartsWith(newline, StringComparison.Ordinal))
                        removeEnd += newline.Length;
                    string withoutRegion = source.Remove(begin, removeEnd - begin);
                    return withoutRegion.Insert(open + 1, newline + block + newline);
                }
            }
            throw new InvalidOperationException("生成区域缺少 #endregion，未写入文件。");
        }
    }
}
