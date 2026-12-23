# GameRes texture import settings

Use this workflow when importing or preparing GameRes textures. The bundled `TextureImportSettings.cs` comes from the project's existing image importer; its namespace is generalized to `UnityGame.Editor`, C# encoding is normalized to UTF-8 BOM, and the current policy uses source-size-based Max Size capped at 1024 with ASTC 4×4. Do not apply these UI rules to all textures just because this skill is loaded.

## Default behavior

- Only asset paths containing `/GameRes/` are affected.
- Set `textureType=Sprite`, `spriteImportMode=Single`, and `alphaIsTransparency=true`.
- Set `spritePixelsPerUnit=100` for imported UI Sprites; do not change PPU to compensate for layout or source export scale. Check UI dimensions, native size and sliced borders after updating an existing Sprite.
- Disable mipmaps.
- Read source dimensions with `TextureImporter.GetSourceTextureWidthAndHeight` and set `maxTextureSize=Mathf.Min(1024, Mathf.NextPowerOfTwo(Mathf.Max(width,height)))`. This restores the source-size-based rule with a 1024×1024 upper limit. If dimensions are unavailable, cap the existing Max Size at 1024. This is an import size limit, not a request to force every image to a square.
- Override the **currently active** build platform to `ASTC_4x4`, carrying over that Max Size. Android maps to `Android`, iOS to `iPhone`, desktop targets to `Standalone`; other build targets fall back to `Standalone` in the source implementation.
- Other platform overrides are not automatically populated. Existing Sprite mode, mipmap and active-platform override choices inside GameRes will be replaced when those textures reimport.

## Integrate automatically within the task

1. Search for existing `TextureImportSettings` and equivalent texture `AssetPostprocessor` logic. Preserve project customizations; avoid installing a duplicate class/postprocessor. Check active target, folder scope, Sprite Multiple slicing, normal maps, render textures, and other deliberate exceptions before adopting this UI image policy.
2. After compatibility inspection, run:

   ```bash
   python3 <skill-root>/scripts/install_texture_import_settings.py --project <unity-project-root>
   ```

   Replace `<skill-root>` with this skill's actual location. `--dry-run` checks without writing. The helper installs `Assets/Editor/Import/TextureImportSettings.cs` with UTF-8 BOM, preserves an existing file with that name, and requires a recognizable Unity 2022.3+ project. If a custom ancestor asmdef exists, keep the importer in a suitable Editor-only assembly. Unity generates a new `.meta`; do not reuse the source project's GUID.
3. Inspect Console compilation errors. Installation affects future import/reimport events; validate with only task-relevant textures or disposable fixtures rather than a full-project reimport.

## Target-specific checks

The source's ASTC rule is a project policy, not a claim that every desktop/WebGL/legacy device can use ASTC natively. Preserve the rule in the template, but adapt the platform mapping/compression when the destination project's actual targets require it. The source-size-based Max Size capped at 1024 applies to both the default texture settings and the active-platform override.

If GameRes also contains non-Sprite resources, narrow the importer to the intended Sprite paths or exclude those resources before enabling it.

For validation, check source-size-based Max Size capped at 1024 in both default and active-platform settings (for example, longest edge 300 → 512, 800 → 1024, 2048 → 1024), Sprite Single, Pixels Per Unit 100, mipmaps disabled, the active-platform override, and an out-of-scope texture remaining untouched. Check actual PNG and JPEG fixtures separately when both are in scope. Verify the target project's build/runtime behavior for its chosen compression; copying the template and checking installer behavior alone is not Unity/device validation.
