"""Validated project mappings, source preflight and resource identity resolution."""
import copy
import json
import math
import re
from pathlib import Path

GUID_KEYS = {'Image', 'Text', 'Button', 'Outline', 'InputField', 'Slider', 'GridLayoutGroup',
             'VerticalLayoutGroup', 'HorizontalLayoutGroup', 'ScrollRect', 'RectMask2D'}
SUPPORTED = {'cc.Sprite', 'cc.Label', 'cc.RichText', 'cc.LabelOutline', 'cc.Button', 'cc.Layout',
             'cc.ScrollView', 'cc.ProgressBar', 'cc.Slider', 'cc.Mask', 'cc.EditBox', 'cc.BlockInputEvents'}
DEFAULT_CONFIG = {'schema_version': 1, 'source_format': 'legacy-cc-node', 'component_guids': {},
                  'font': {}, 'text': {'best_fit': True, 'rich_text': False},
                  'component_aliases': {}, 'resources': {}, 'prefab_scripts': {}, 'script_conventions': {}, 'root_position': 'preserve', 'allow_unique_filename_fallback': False}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ValueError('Duplicate JSON key: ' + str(key))
        result[key] = value
    return result


def read_json(path):
    with Path(path).open(encoding='utf-8-sig') as handle:
        return json.load(handle, object_pairs_hook=unique_object)


def guid(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-fA-F]{32}', value) is not None


def file_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value != 0 and -(2 ** 63) <= value < 2 ** 63


def relative_path(value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError('Resource paths must be nonempty relative POSIX paths.')
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Resource path must stay within the configured textures directory: ' + value)
    return path.as_posix()


def load_config(path=None):
    if path is None:
        value = {}
    elif isinstance(path, dict):
        value = copy.deepcopy(path)
    elif isinstance(path, (str, Path)):
        value = read_json(path)
    else:
        raise ValueError('Config must be a mapping or JSON file path.')
    if not isinstance(value, dict) or set(value) - set(DEFAULT_CONFIG):
        raise ValueError('Invalid config object or unknown config keys.')
    result = copy.deepcopy(DEFAULT_CONFIG)
    for key, entry in value.items():
        if isinstance(result[key], dict) and isinstance(entry, dict):
            result[key].update(entry)
        else:
            result[key] = entry
    if type(result['schema_version']) is not int or result['schema_version'] != 1 or result['source_format'] != 'legacy-cc-node':
        raise ValueError('Only schema_version=1 and source_format=legacy-cc-node are supported.')
    if type(result['allow_unique_filename_fallback']) is not bool:
        raise ValueError('allow_unique_filename_fallback must be a boolean.')
    for key in ['component_guids', 'font', 'text', 'component_aliases', 'resources', 'prefab_scripts', 'script_conventions']:
        if not isinstance(result[key], dict):
            raise ValueError(key + ' must be an object.')
    if set(result['component_guids']) - GUID_KEYS:
        raise ValueError('Unknown component_guids keys.')
    for name, entry in result['component_guids'].items():
        if not guid(entry):
            raise ValueError('Invalid component GUID: ' + name)
    if set(result['font']) - {'guid', 'file_id'}:
        raise ValueError('Unknown font keys.')
    if 'guid' in result['font'] and not guid(result['font']['guid']):
        raise ValueError('Invalid font GUID.')
    if 'file_id' in result['font'] and not file_id(result['font']['file_id']):
        raise ValueError('Invalid font file_id.')
    if set(result['text']) - {'best_fit', 'rich_text'} or any(type(x) is not bool for x in result['text'].values()):
        raise ValueError('text accepts only boolean best_fit and rich_text.')
    if not isinstance(result['root_position'], str) or result['root_position'] not in {'preserve', 'zero'}:
        raise ValueError('root_position must be preserve or zero.')
    for name, target in result['component_aliases'].items():
        if not isinstance(name, str) or not name or name in SUPPORTED | {'cc.Node','cc.Prefab','cc.PrefabInfo','cc.UITransform'} or not isinstance(target, str) or target not in SUPPORTED:
            raise ValueError('Aliases must map a custom component type to a supported built-in type.')
    normalized_scripts = {}
    for path_key, script_guid in result['prefab_scripts'].items():
        normalized = relative_path(path_key)
        if not normalized.endswith('.prefab') or not guid(script_guid):
            raise ValueError('prefab_scripts requires relative .prefab paths and GUIDs.')
        if normalized in normalized_scripts:
            raise ValueError('Duplicate normalized prefab_scripts path: ' + normalized)
        normalized_scripts[normalized] = script_guid
    result['prefab_scripts'] = normalized_scripts
    allowed_conventions = {'view_base','initialize','destroy','close','show','event_send','event_register','event_remove','storage','asset_loader','async_style','tween'}
    if set(result['script_conventions']) - allowed_conventions or any(not isinstance(x, str) or not x.strip() for x in result['script_conventions'].values()):
        raise ValueError('Invalid script_conventions keys/values.')
    for uuid, entry in result['resources'].items():
        if not isinstance(uuid, str) or not uuid or not isinstance(entry, dict):
            raise ValueError('resources maps source UUID strings to objects.')
        if set(entry) - {'path', 'sprite', 'file_id', 'guid'} or 'path' not in entry:
            raise ValueError('Resource mapping requires path and optional sprite/file_id/guid: ' + uuid)
        entry['path'] = relative_path(entry['path'])
        if 'sprite' in entry and (not isinstance(entry['sprite'], str) or not entry['sprite']):
            raise ValueError('Invalid resource sprite name: ' + uuid)
        if 'file_id' in entry and not file_id(entry['file_id']):
            raise ValueError('Invalid resource file_id: ' + uuid)
        if 'guid' in entry and not guid(entry['guid']):
            raise ValueError('Invalid resource GUID: ' + uuid)
    return result


def finite(values, label):
    try:
        valid = all(isinstance(x, (float, int)) and not isinstance(x, bool) and math.isfinite(x) for x in values)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('Non-finite or non-numeric ' + label)


def quaternion(node):
    arr = node.get('_trs', {}).get('array', [0, 0, 0, 0, 0, 0, 1, 1, 1, 1])
    q = arr[3:7]
    maximum = max(abs(x) for x in q)
    if maximum < 1e-12:
        raise ValueError('Zero quaternion on node ' + str(node.get('_name', '')))
    scaled = [x / maximum for x in q]
    norm = math.sqrt(sum(x * x for x in scaled))
    return tuple(x / norm for x in scaled)


def preflight(data, config, unknown='error', diagnostics=None, source='<memory>'):
    diagnostics = diagnostics if diagnostics is not None else []
    if unknown not in {'error', 'warn'}:
        raise ValueError('unknown-components must be error or warn.')
    if not isinstance(data, list) or not data or not all(isinstance(x, dict) for x in data):
        raise ValueError(str(source) + ': expected a nonempty legacy Cocos JSON object array.')
    if any(x.get('__type__') == 'cc.UITransform' or any(k in x for k in ('_lpos', '_lrot', '_lscale')) for x in data):
        raise ValueError(str(source) + ': unsupported UITransform/3.x-style node format; no guessed conversion.')
    if any(not isinstance(x.get('__type__'), str) for x in data):
        raise ValueError(str(source) + ': records require string __type__ values.')
    nodes = {i for i, x in enumerate(data) if x.get('__type__') == 'cc.Node'}
    if not nodes:
        raise ValueError(str(source) + ': no cc.Node root.')
    roots = [i for i in nodes if data[i].get('_parent') in (None, {})]
    if len(roots) != 1:
        raise ValueError(str(source) + ': expected exactly one root node.')
    def ref(value):
        if not isinstance(value, dict) or set(value) != {'__id__'} or type(value['__id__']) is not int or not 0 <= value['__id__'] < len(data):
            raise ValueError(str(source) + ': invalid object reference ' + repr(value))
        return value['__id__']
    def scan(value):
        if isinstance(value, dict):
            if '__id__' in value:
                ref(value)
            else:
                for entry in value.values(): scan(entry)
        elif isinstance(value, list):
            for entry in value: scan(entry)
    scan(data)
    visited, owned = set(), set()
    def visit(index):
        if index in visited:
            raise ValueError(str(source) + ': cyclic/shared child node.')
        visited.add(index)
        node = data[index]
        if not isinstance(node.get('_name',''), str) or type(node.get('_active',True)) is not bool:
            raise ValueError('Invalid node name/active fields.')
        if '_opacity' in node: finite([node['_opacity']], '_opacity')
        if '_color' in node:
            if not isinstance(node['_color'], dict): raise ValueError('Invalid node color.')
            finite([node['_color'].get(k,255) for k in 'rgba'], 'node color')
        for field in ('_children', '_components'):
            if not isinstance(node.get(field, []), list):
                raise ValueError(str(source) + ': ' + field + ' must be an array.')
        if '_trs' in node:
            trs = node['_trs']
            if not isinstance(trs, dict) or not isinstance(trs.get('array'), list) or len(trs['array']) != 10:
                raise ValueError(str(source) + ': _trs.array must contain position(3), quaternion(4), scale(3).')
            finite(trs['array'], '_trs')
        if any(k in node for k in ('_position', '_rotation', '_rotationX', '_rotationY', '_scale')):
            raise ValueError(str(source) + ': unsupported alternative transform fields; normalize to _trs first.')
        quaternion(node)
        for field, defaults in [('_contentSize', {'width':100, 'height':100}), ('_anchorPoint', {'x':0.5,'y':0.5})]:
            val = node.get(field, defaults)
            if not isinstance(val, dict): raise ValueError('Invalid ' + field)
            finite([val.get(k, default) for k, default in defaults.items()], field)
        for item in node.get('_components', []):
            ci = ref(item)
            if ci in owned or ci in nodes:
                raise ValueError(str(source) + ': duplicate/invalid component ownership.')
            owned.add(ci)
            comp = data[ci]
            if 'node' in comp and ref(comp['node']) != index:
                raise ValueError(str(source) + ': component points to a different node.')
            original = comp.get('__type__')
            target = config['component_aliases'].get(original, original)
            if target not in SUPPORTED:
                message = {'kind':'unknown_component', 'severity':'error' if unknown=='error' else 'warning', 'source':str(source), 'node':node.get('_name'), 'node_index':index, 'component_index':ci, 'type':original}
                diagnostics.append(message)
                if unknown == 'error': raise ValueError('Unsupported component: ' + json.dumps(message, ensure_ascii=False))
                continue  # Payload of an explicitly skipped component is not interpreted.
            numeric_fields = {
                'cc.Label':['_fontSize','_lineHeight','_N$horizontalAlign'],
                'cc.RichText':['_fontSize','_lineHeight','_N$horizontalAlign'],
                'cc.LabelOutline':['_width'],
                'cc.Layout':['_N$layoutType','_N$paddingLeft','_N$paddingRight','_N$paddingTop','_N$paddingBottom','_N$spacingX','_N$spacingY'],
                'cc.ProgressBar':['_N$mode','_N$direction','_N$progress'],
                'cc.Slider':['_N$mode','_N$direction','_N$progress'],
                'cc.EditBox':['maxLength']}
            finite([comp[k] for k in numeric_fields.get(target,[]) if k in comp], 'component numeric fields')
            boolean_fields = ['horizontal','vertical'] if target=='cc.ScrollView' else ['_N$reverse'] if target in {'cc.ProgressBar','cc.Slider'} else []
            for field in boolean_fields:
                if field in comp and type(comp[field]) is not bool: raise ValueError('Invalid boolean component field: ' + field)
            if target == 'cc.LabelOutline' and '_color' in comp:
                if not isinstance(comp['_color'], dict): raise ValueError('Invalid outline color.')
                finite([comp['_color'].get(k,255) for k in 'rgba'], 'outline color')
            if target == 'cc.Sprite':
                sprite_frame = comp.get('_spriteFrame')
                if sprite_frame not in (None, {}) and (not isinstance(sprite_frame, dict) or not isinstance(sprite_frame.get('__uuid__'), str) or not sprite_frame['__uuid__']):
                    raise ValueError(str(source) + ': invalid SpriteFrame UUID reference.')
            reference_roles = {
                'cc.ScrollView': {'content':{'cc.Node'}, '_N$content':{'cc.Node'}},
                'cc.ProgressBar': {'_N$barSprite':{'cc.Sprite'}, '_N$handle':{'cc.Sprite'}},
                'cc.Slider': {'_N$barSprite':{'cc.Sprite'}, '_N$handle':{'cc.Sprite'}},
                'cc.EditBox': {'_N$background':{'cc.Sprite'}, '_N$textLabel':{'cc.Label','cc.RichText'}, '_N$placeholderLabel':{'cc.Label','cc.RichText'}}}
            for field, allowed_types in reference_roles.get(target,{}).items():
                value = comp.get(field)
                if value in (None, {}): continue
                referenced = data[ref(value)]
                referenced_type = config['component_aliases'].get(referenced['__type__'],referenced['__type__'])
                if referenced_type not in allowed_types:
                    raise ValueError(str(source) + ': invalid control reference type for ' + target + '.' + field)
            if target == 'cc.Layout' and comp.get('_N$layoutType', 0) not in (0,1,2,3):
                raise ValueError(str(source) + ': unsupported layout type.')
        for item in node.get('_children', []):
            child = ref(item)
            if child not in nodes or ref(data[child].get('_parent')) != index:
                raise ValueError(str(source) + ': invalid child/parent relationship.')
            visit(child)
    visit(roots[0])
    if visited != nodes:
        raise ValueError(str(source) + ': unreachable nodes.')
    # Unowned component-like records must not disappear without diagnostics.
    for i, obj in enumerate(data):
        if i not in owned and i not in nodes and obj.get('__type__') not in {'cc.Prefab', 'cc.PrefabInfo'}:
            raise ValueError(str(source) + ': unowned or unsupported record at index ' + str(i))
    return roots[0]


def source_resources(directory):
    root = Path(directory).resolve()
    if not root.is_dir(): raise ValueError('Missing Cocos sprite directory: ' + str(root))
    result = {}
    for meta in sorted(root.rglob('*.meta')):
        obj = read_json(meta)
        if not isinstance(obj, dict): raise ValueError('Invalid source metadata: ' + str(meta))
        sub_metas = obj.get('subMetas', {})
        if not isinstance(sub_metas, dict): raise ValueError('subMetas must be an object: ' + str(meta))
        for name, sub in sub_metas.items():
            if not isinstance(sub, dict) or 'uuid' not in sub: continue
            uuid = sub['uuid']
            if not isinstance(uuid, str) or not uuid: raise ValueError('Invalid source UUID: ' + str(meta))
            border = tuple(sub.get(k, 0) or 0 for k in ['borderLeft','borderBottom','borderRight','borderTop'])
            finite(border, 'sprite border')
            entry = {'path':meta.relative_to(root).as_posix()[:-5], 'sprite':name, 'border':border}
            if uuid in result and result[uuid] != entry:
                raise ValueError('Duplicate source UUID: ' + uuid)
            result[uuid] = entry
    return result


def scalar_name(raw):
    if raw.startswith('"'):
        return json.loads(raw)
    if raw.startswith("'"):
        if not raw.endswith("'"): raise ValueError('Invalid quoted Sprite name.')
        return raw[1:-1].replace("''", "'")
    return raw


def sprite_entries(content):
    """Read actual entry IDs, stopping at the entry boundary (not nested texture names)."""
    entries = {}
    entry_indent = None
    name = internal = None
    def flush():
        if name is not None:
            if name in entries: raise ValueError('Duplicate sprite name: ' + name)
            entries[name] = internal
    for line in content.splitlines():
        marker = re.match(r'(\s*)- serializedVersion:', line)
        if marker:
            flush(); entry_indent = len(marker.group(1)); name = internal = None
            continue
        if entry_indent is None: continue
        indent = len(line) - len(line.lstrip())
        if line.strip() and indent <= entry_indent:
            flush(); entry_indent = None; name = internal = None
            continue
        if indent != entry_indent + 2: continue
        match = re.match(r'\s*name:\s*(.*?)\s*$', line)
        if match: name = scalar_name(match.group(1))
        match = re.match(r'\s*internalID:\s*(-?\d+)\s*$', line)
        if match: internal = int(match.group(1))
    flush()
    table = re.search(r'(?m)^([ \t]*)nameFileIdTable:\s*\r?\n((?:\1[ \t]+[^\r\n]*\r?\n?)*)', content)
    if table:
        for line in table.group(2).splitlines():
            match = re.match(r'\s*(.+):\s*(-?\d+)\s*$', line)
            if match:
                name_key = scalar_name(match.group(1)); value = int(match.group(2))
                if entries.get(name_key) not in (None, value): raise ValueError('Conflicting Sprite internal IDs: ' + name_key)
                entries[name_key] = value
    return entries


def unity_resources(directory):
    root = Path(directory).resolve()
    if not root.is_dir(): raise ValueError('Missing Unity textures directory: ' + str(root))
    result = {}
    seen_guids = {}
    for meta in sorted(root.rglob('*.meta')):
        if meta.name[:-5].lower().endswith(('.png','.jpg','.jpeg','.tga','.psd','.bmp','.tif','.tiff')):
            if not Path(str(meta)[:-5]).is_file():
                raise ValueError('Missing Unity texture asset for metadata: ' + str(meta))
            text = meta.read_bytes().decode('utf-8')
            match = re.search(r'(?m)^guid:\s*([a-fA-F0-9]{32})\s*$', text.lstrip('\ufeff'))
            if not match: raise ValueError('Missing/invalid Unity GUID: ' + str(meta))
            identity = match.group(1).lower()
            if identity in seen_guids: raise ValueError('Duplicate Unity GUID: ' + identity)
            seen_guids[identity] = meta
            mode = re.search(r'(?m)^\s*spriteMode:\s*(\d+)\s*$', text)
            mode = int(mode.group(1)) if mode else 0
            path = meta.relative_to(root).as_posix()[:-5]
            result[path] = {'guid':identity, 'mode':mode, 'entries':sprite_entries(text) if mode==2 else {}, 'meta':str(meta), 'text':text}
    return result


def resolve_resources(uuids, source, targets, config, prefix_module=False, diagnostics=None):
    diagnostics = diagnostics if diagnostics is not None else []
    result = {}
    target_owners = {}
    for uuid in sorted(set(uuids)):
        explicit = config['resources'].get(uuid)
        origin = source.get(uuid)
        if origin is None and explicit is None: raise ValueError('Unresolved source Sprite UUID: ' + uuid)
        if explicit:
            path = relative_path(explicit['path'])
            if path not in targets: raise ValueError('Explicit target texture not found: ' + path)
        else:
            path = origin['path']
            if path not in targets and prefix_module:
                parts = Path(path).parts
                candidate = parts[0] + '_' + parts[-1] if len(parts)>1 and 'spine' not in [x.lower() for x in parts[:-1]] else parts[-1]
                if candidate in targets: path = candidate
            if path not in targets:
                candidates = [x for x in targets if Path(x).name == Path(origin['path']).name or Path(x).name.endswith('_'+Path(origin['path']).name)]
                if not config['allow_unique_filename_fallback'] or len(candidates) != 1:
                    raise ValueError('Missing/ambiguous target for UUID ' + uuid + ': ' + repr(candidates))
                path = candidates[0]
                diagnostics.append({'kind':'unique_filename_fallback','uuid':uuid,'target':path})
        target = targets[path]
        if target['mode'] not in (1,2):
            raise ValueError('Target texture is not a Sprite: ' + target['meta'])
        if explicit and explicit.get('guid', target['guid']).lower() != target['guid']:
            raise ValueError('Explicit GUID does not match target metadata: ' + uuid)
        sprite = (explicit or {}).get('sprite', origin['sprite'] if origin else None)
        requested_id = (explicit or {}).get('file_id')
        if target['mode']==2:
            if sprite not in target['entries']:
                raise ValueError('Sprite entry missing from target texture: ' + str(sprite))
            known_id = target['entries'][sprite]
            if requested_id and known_id and requested_id != known_id:
                raise ValueError('Explicit Sprite file_id conflicts with target metadata: ' + uuid)
            resolved_id = requested_id or known_id
            if not file_id(resolved_id): raise ValueError('Missing Sprite internalID; export GUID/fileID from Unity or configure it: ' + uuid)
        else:
            resolved_id = requested_id or 21300000
            if resolved_id != 21300000: raise ValueError('Single Sprite file_id must be 21300000.')
        identity = (target['guid'], resolved_id)
        origin_identity = (origin['path'], origin['sprite']) if origin else None
        if identity in target_owners:
            previous_origin, previous_explicit = target_owners[identity]
            if origin_identity != previous_origin and not (explicit and previous_explicit):
                raise ValueError('Different source Sprite identities collapse to one target; configure explicit resource mappings.')
        else:
            target_owners[identity] = (origin_identity, bool(explicit))
        result[uuid] = {'guid':target['guid'], 'file_id':resolved_id, 'path':path, 'sprite':sprite,
                        'mode':target['mode'], 'meta':target['meta'], 'border':origin['border'] if origin else None}
    return result
