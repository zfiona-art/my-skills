# Cocos to Unity Prefab Migration

## Overview

Convert Cocos Creator prefabs (JSON) into Unity prefabs (YAML) while preserving node hierarchy, transform data, and component behavior. Sprite references are resolved across `.meta` files, and nine-slice borders are carried into the Unity sprite importer.

For script migration in this same skill, read [Script Migration](script-migration.md).

## Component Mapping

Read [Component Mapping](component-mapping.md) for the single maintained component/GUID table, layout enumeration, and default font. The supplied values are defaults; override verified target mappings through [Project Configuration](project-mapping.md).

## Sprite Reference Resolution

Identity resolution and Border writes are defined once in [Project Configuration and Resource Identity](project-mapping.md). The converter uses source UUIDs, relative paths and actual Unity Sprite GUID/fileIDs; it rejects ambiguous matches. Border values map to `(left, bottom, right, top)`, and Multiple-mode updates apply only to the selected Sprite entry. `--skip-borders` disables metadata writes, not the source nine-slice Image classification.

## Key Migration Rules

1. **Node Order Preservation**: Cocos `_children` array order must match Unity `m_Children` array order.
2. **RectTransform References**: Unity `m_Children` references RectTransform IDs, not GameObject IDs.
3. **CanvasRenderer**: Required for any node with Image or Text component.
4. **Image Type**: The default is Simple (`m_Type: 0`); bordered sprites and Slider FillRect follow rules 11–12 below.
5. **BestFit**: Defaults to `m_BestFit: 1`; the project `text.best_fit` option can override it.
6. **Font**: Use the verified font mapping from project configuration; the default font is documented in the component reference.
7. **Rich Text**: Defaults to `m_RichText: 0`; use `text.rich_text` only when the target supports the source markup, and validate the result.
8. **Max Size**: Generated Text components set `m_MaxSize` to the same value as `m_FontSize`.
9. **Missing SpriteFrame**: If a Cocos `cc.Sprite` has no `_spriteFrame`, still generate the Unity `Image`, but set its color alpha to zero (`m_Color.a: 0`) so the image is invisible.
10. **Pivot and Anchors**: Map the Cocos node's `_anchorPoint.x` and `_anchorPoint.y` to Unity `RectTransform.m_Pivot`. Do not derive Unity anchors from the Cocos anchor point; keep ordinary nodes' `m_AnchorMin` and `m_AnchorMax` centered (`{x: 0.5, y: 0.5}`). Slider FillRect is the explicit exception in rule 11.
11. **Slider FillRect**: Set the FillRect Image to Filled (`m_Type: 3`) with Horizontal fill (`m_FillMethod: 0`). Stretch its RectTransform to its parent and inset every edge by 3 pixels: `m_AnchorMin: {x: 0, y: 0}`, `m_AnchorMax: {x: 1, y: 1}`, `m_OffsetMin: {x: 3, y: 3}`, and `m_OffsetMax: {x: -3, y: -3}`.
12. **Nine-Slice Images**: Preserve all four Cocos sprite border values during image migration. If any border is non-zero, the Unity Sprite importer must contain the mapped `spriteBorder`, and every generated `Image` that uses that sprite must be Sliced (`m_Type: 1`) unless it is a Slider FillRect, whose Filled type takes precedence.
13. **GridLayoutGroup CellSize**: Derived from first child node's `_contentSize`; with no children the inherited fallback is 180×243. For an empty/dynamic grid, verify the actual Item size in the destination project before acceptance; the fallback is not a measured source value.
14. **Layout Type**: Follow the enumeration in the component reference; NONE must not create a LayoutGroup.

## Transforms

Preserve position, normalized quaternion rotation and scale for all nodes. Root position is preserved by default; `root_position=zero` opts into the old project-specific centering behavior. Supported transform fields and rejection rules are maintained in the execution contract.

## Usage

Run commands from the merged skill root (the directory containing `SKILL.md`), or replace `scripts/convert_prefabs.py` with its absolute path. All example project paths must be replaced with actual task paths. Add `--config project-mapping.json --dry-run` for a preflight; perform the same command without `--dry-run` after resolving diagnostics. Existing outputs require explicit `--overwrite`. Batch outputs retain relative input subdirectories.

### Single Prefab Conversion

```bash
python3 scripts/convert_prefabs.py \
  --input cocos_game_arrow/assets/subb/prefab/MyView.prefab \
  --output unity_game_arrow/Assets/GameRes/Prefabs/MyView.prefab \
  --cocos-sprites cocos_game_arrow/assets/subb/sprite \
  --unity-textures unity_game_arrow/Assets/GameRes/Textures
```

### Batch Conversion

```bash
python3 scripts/convert_prefabs.py \
  --batch \
  --input cocos_game_arrow/assets/subb/prefab \
  --output unity_game_arrow/Assets/GameRes/Prefabs \
  --cocos-sprites cocos_game_arrow/assets/subb/sprite \
  --unity-textures unity_game_arrow/Assets/GameRes/Textures
```

## Resources

- `scripts/convert_prefabs.py` + `scripts/migration_support.py` - Converter, project mappings, format preflight and resource identity; distribute both scripts together
- [Component Mapping](component-mapping.md) - Detailed component mapping with property tables and YAML examples
