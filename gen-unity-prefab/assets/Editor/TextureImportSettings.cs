using UnityEditor;
using UnityEngine;

namespace UnityGame.Editor
{
    /// <summary>
    /// 图片导入后处理：仅对 GameRes 路径下的图片生效
    /// - 设为 Sprite 模式，Pixels Per Unit 固定为 100
    /// - 取消 Mip Maps
    /// - MaxSize 按源图最长边向上取 2 的幂，且不超过 1024
    /// - 当前平台压缩格式设为 ASTC 4x4 Block
    /// </summary>
    public class TextureImportSettings : AssetPostprocessor
    {
        private void OnPreprocessTexture()
        {
            if (!assetPath.Contains("/GameRes/"))
                return;

            var importer = (TextureImporter)assetImporter;

            // 设为 Sprite（单图）
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100;
            importer.alphaIsTransparency = true;

            // 取消 Mip Maps
            importer.mipmapEnabled = false;

            // MaxSize 按源图最长边向上取 2 的幂，且不超过 1024
            importer.GetSourceTextureWidthAndHeight(out int width, out int height);
            int maxDimension = Mathf.Max(width, height);
            importer.maxTextureSize = maxDimension > 0
                ? Mathf.Min(1024, Mathf.NextPowerOfTwo(maxDimension))
                : Mathf.Min(1024, importer.maxTextureSize);

            // 当前平台压缩格式 ASTC 4x4
            BuildTarget buildTarget = EditorUserBuildSettings.activeBuildTarget;
            string platform = GetPlatformString(buildTarget);

            var platformSettings = new TextureImporterPlatformSettings
            {
                name = platform,
                overridden = true,
                format = TextureImporterFormat.ASTC_4x4,
                maxTextureSize = importer.maxTextureSize
            };

            importer.SetPlatformTextureSettings(platformSettings);
        }

        private static string GetPlatformString(BuildTarget target)
        {
            switch (target)
            {
                case BuildTarget.iOS:
                    return "iPhone";
                case BuildTarget.Android:
                    return "Android";
                case BuildTarget.StandaloneWindows:
                case BuildTarget.StandaloneWindows64:
                case BuildTarget.StandaloneOSX:
                case BuildTarget.StandaloneLinux64:
                    return "Standalone";
                default:
                    return "Standalone";
            }
        }
    }
}
