"""Disposable fixtures for actual conversion, preflight, resource and write behavior."""
import importlib.util
import json
import contextlib
import io
import math
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import convert_prefabs as c
from migration_support import load_config, preflight

G1 = '1234567890abcdef1234567890abcdef'
G2 = 'abcdef1234567890abcdef1234567890'


def node(name='Root', parent=None, children=None, components=None, trs=None):
    result = {'__type__':'cc.Node','_name':name,'_parent':parent,'_children':children or [],
              '_components':components or [],'_contentSize':{'width':100,'height':80},
              '_anchorPoint':{'x':0.25,'y':0.75}}
    if trs is not None: result['_trs']={'array':trs}
    return result


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cocos-generalize-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.src = self.root/'input'; self.csprites=self.root/'cocos'; self.textures=self.root/'unity'
        for p in [self.src,self.csprites,self.textures]: p.mkdir()
        self.input=self.src/'View.prefab'; self.output=self.root/'out/View.prefab'
        self.save([node()])

    def save(self,data,path=None):
        path=path or self.input; path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(data)); return path

    def run_conversion(self,**kwargs):
        return c.run_conversion(self.input,self.output,self.csprites,self.textures,**kwargs)

    def sprite(self,uuid='u',path='panel.png',guid=G1,name='panel',border=(1,2,3,4),multiple=False,internal=123456):
        source=self.csprites/(path+'.meta'); source.parent.mkdir(parents=True,exist_ok=True)
        source.write_text(json.dumps({'subMetas':{name:dict(uuid=uuid,**dict(zip(['borderLeft','borderBottom','borderRight','borderTop'],border)))}}))
        target=self.textures/(path+'.meta'); target.parent.mkdir(parents=True,exist_ok=True)
        text='fileFormatVersion: 2\nguid: '+guid+'\nTextureImporter:\n  spriteMode: '+('2' if multiple else '1')+'\n  spriteBorder: {x: 0, y: 0, z: 0, w: 0}\n'
        if multiple:
            text+='  spriteSheet:\n    sprites:\n    - serializedVersion: 2\n      name: '+name+'\n      internalID: '+str(internal)+'\n      border: {x: 0, y: 0, z: 0, w: 0}\n'
        target.write_text(text)
        Path(str(target)[:-5]).write_bytes(b'metadata-resolution fixture; no image decoding in this test')
        return target

    def sprite_data(self,uuid='u'):
        return [node(components=[{'__id__':1}]),{'__type__':'cc.Sprite','node':{'__id__':0},'_spriteFrame':{'__uuid__':uuid}}]

    def test_rotation_and_root_translation_preserved(self):
        self.save([node(trs=[11,22,3,0,0,math.sqrt(.5),math.sqrt(.5),2,3,1])])
        self.run_conversion(); out=self.output.read_text()
        rotation=re.search(r'm_LocalRotation: \{x: ([^,]+), y: ([^,]+), z: ([^,]+), w: ([^}]+)\}',out)
        for actual,expected in zip(rotation.groups(),[0,0,math.sqrt(.5),math.sqrt(.5)]):
            self.assertAlmostEqual(float(actual),expected)
        self.assertIn('m_AnchoredPosition: {x: 11, y: 22}',out)
        self.assertIn('m_LocalScale: {x: 2, y: 3, z: 1}',out)

    def test_root_zero_is_explicit(self):
        self.save([node(trs=[11,22,0,0,0,0,1,1,1,1])]); self.run_conversion(config={'root_position':'zero'})
        self.assertIn('m_AnchoredPosition: {x: 0, y: 0}',self.output.read_text())

    def test_unknown_default_failure_leaves_no_output(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'custom.Widget','node':{'__id__':0}}])
        with self.assertRaisesRegex(ValueError,'Unsupported component'): self.run_conversion()
        self.assertFalse(self.output.exists())

    def test_unknown_warn_report_is_explicitly_lossy(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'custom.Widget','node':{'__id__':0}}])
        report=self.run_conversion(unknown_components='warn')
        self.assertTrue(report['lossy']); self.assertEqual(report['diagnostics'][0]['type'],'custom.Widget')
        self.assertTrue(self.output.exists())

    def test_alias_and_component_guid_config(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'custom.Click','node':{'__id__':0}}])
        self.run_conversion(config={'component_aliases':{'custom.Click':'cc.Button'},'component_guids':{'Button':G2}})
        self.assertIn('guid: '+G2,self.output.read_text())

    def test_font_and_text_config(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'cc.Label','node':{'__id__':0},'_string':'Hello','_fontSize':30}])
        self.run_conversion(config={'font':{'guid':G2,'file_id':12800001},'text':{'best_fit':False,'rich_text':True}})
        out=self.output.read_text(); self.assertIn('fileID: 12800001, guid: '+G2,out)
        self.assertIn('m_BestFit: 0',out); self.assertIn('m_RichText: 1',out); self.assertIn('m_MaxSize: 30',out)

    def test_single_sprite_identity_and_border(self):
        meta=self.sprite(); self.save(self.sprite_data()); report=self.run_conversion()
        self.assertIn('fileID: 21300000, guid: '+G1,self.output.read_text())
        self.assertIn('m_Type: 1',self.output.read_text()); self.assertIn('spriteBorder: {x: 1, y: 2, z: 3, w: 4}',meta.read_text())
        self.assertEqual(report['resources']['u']['path'],'panel.png')

    def test_multiple_sprite_internal_id(self):
        meta=self.sprite(multiple=True,internal=213456789); self.save(self.sprite_data()); self.run_conversion()
        self.assertIn('fileID: 213456789, guid: '+G1,self.output.read_text())
        self.assertIn('      border: {x: 1, y: 2, z: 3, w: 4}',meta.read_text())
        self.assertIn('  spriteBorder: {x: 0, y: 0, z: 0, w: 0}',meta.read_text())

    def test_multiple_missing_id_requires_mapping(self):
        meta=self.sprite(multiple=True); meta.write_text(meta.read_text().replace('      internalID: 123456\n',''))
        self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'internalID'): self.run_conversion()
        self.run_conversion(config={'resources':{'u':{'path':'panel.png','sprite':'panel','file_id':9876}}})
        self.assertIn('fileID: 9876, guid: '+G1,self.output.read_text())

    def test_explicit_resource_mapping_and_mismatch(self):
        self.sprite(); meta=self.textures/'panel.png.meta'; meta.rename(self.textures/'renamed.png.meta'); (self.textures/'panel.png').rename(self.textures/'renamed.png'); self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'GUID does not match'):
            self.run_conversion(config={'resources':{'u':{'path':'renamed.png','guid':G2}}})
        self.run_conversion(config={'resources':{'u':{'path':'renamed.png','guid':G1}}})
        self.assertIn(G1,self.output.read_text())

    def test_duplicate_basenames_resolve_by_relative_path(self):
        self.sprite('u1','a/panel.png',G1); self.sprite('u2','b/panel.png',G2)
        data=[node(children=[{'__id__':1},{'__id__':2}]),node('A',{'__id__':0},components=[{'__id__':3}]),node('B',{'__id__':0},components=[{'__id__':4}]),{'__type__':'cc.Sprite','node':{'__id__':1},'_spriteFrame':{'__uuid__':'u1'}},{'__type__':'cc.Sprite','node':{'__id__':2},'_spriteFrame':{'__uuid__':'u2'}}]
        self.save(data); report=self.run_conversion(); self.assertEqual(report['resources']['u1']['guid'],G1); self.assertEqual(report['resources']['u2']['guid'],G2)

    def test_ambiguous_fallback_stops(self):
        self.sprite(); meta=self.textures/'panel.png.meta'; meta.unlink()
        for directory,g in [('a',G1),('b',G2)]:
            p=self.textures/directory/'panel.png.meta'; p.parent.mkdir(); p.write_text('guid: '+g+'\nspriteMode: 1\nspriteBorder: {x: 0, y: 0, z: 0, w: 0}\n'); Path(str(p)[:-5]).write_bytes(b'fixture')
        self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'ambiguous'): self.run_conversion()
        self.assertFalse(self.output.exists())

    def test_batch_preserves_same_basename_paths(self):
        self.input.unlink()
        for folder in ['a','b']: self.save([node(folder)],self.src/folder/'Same.prefab')
        count=c.convert_batch(self.src,self.output.parent,self.csprites,self.textures)
        self.assertEqual(count,2); self.assertTrue((self.output.parent/'a/Same.prefab').exists()); self.assertTrue((self.output.parent/'b/Same.prefab').exists())

    def test_existing_output_requires_explicit_overwrite(self):
        self.output.parent.mkdir(); self.output.write_text('existing')
        with self.assertRaisesRegex(ValueError,'Output exists'): self.run_conversion()
        self.assertEqual(self.output.read_text(),'existing')
        self.run_conversion(overwrite=True); self.assertIn('GameObject:',self.output.read_text())

    def test_invalid_batch_leaves_all_files_unchanged(self):
        meta=self.sprite(); before=meta.read_bytes(); self.save(self.sprite_data()); self.save({'bad':True},self.src/'Bad.prefab')
        with self.assertRaises(ValueError): c.convert_batch(self.src,self.output.parent,self.csprites,self.textures)
        self.assertFalse(self.output.parent.exists()); self.assertEqual(meta.read_bytes(),before)

    def test_dry_run_writes_nothing(self):
        meta=self.sprite(); self.save(self.sprite_data()); before=meta.read_bytes()
        report=self.run_conversion(dry_run=True)
        self.assertEqual(report['status'],'checked'); self.assertFalse(self.output.parent.exists()); self.assertEqual(meta.read_bytes(),before)

    def test_skip_borders(self):
        meta=self.sprite(); self.save(self.sprite_data()); before=meta.read_bytes(); self.run_conversion(skip_borders=True)
        self.assertEqual(meta.read_bytes(),before); self.assertIn('m_Type: 1',self.output.read_text())

    def test_prefix_module_and_script_attachment(self):
        self.sprite(path='common/panel.png'); (self.textures/'common/panel.png.meta').rename(self.textures/'common_panel.png.meta'); (self.textures/'common/panel.png').rename(self.textures/'common_panel.png')
        scripts=self.root/'scripts'; scripts.mkdir(); (scripts/'View.cs').write_text('public class View {}',encoding='utf-8-sig'); (scripts/'View.cs.meta').write_text('guid: '+G2+'\n')
        self.save(self.sprite_data()); self.run_conversion(prefix_module=True,unity_scripts_dir=scripts)
        self.assertIn(G2,self.output.read_text())

    def test_duplicate_script_class_refused(self):
        scripts=self.root/'scripts'; scripts.mkdir()
        for name,g in [('a',G1),('b',G2)]:
            (scripts/(name+'.cs')).write_text('public class View {}',encoding='utf-8-sig'); (scripts/(name+'.cs.meta')).write_text('guid: '+g+'\n')
        with self.assertRaisesRegex(ValueError,'Ambiguous'): self.run_conversion(unity_scripts_dir=scripts)

    def test_format_failures(self):
        cases=[{},[],[node(trs=[1,2])],[node(trs=[0,0,0,0,0,0,0,1,1,1])],[dict(node(),_lpos={'x':1})],[node(children=[{'__id__':-1}])],[node('a'),node('b')],[node(components=[{'__id__':1}]),{'__type__':'cc.Layout','_N$layoutType':99}]]
        for data in cases:
            with self.subTest(data=data):
                self.save(data)
                with self.assertRaises(ValueError): self.run_conversion()
                self.assertFalse(self.output.exists())

    def test_invalid_configs(self):
        for cfg in [{'typo':1},{'font':{'guid':'bad'}},{'resources':{'u':{'path':'../escape.png'}}},{'text':{'best_fit':1}},{'source_format':'cocos3'},{'component_aliases':{'cc.Sprite':'cc.Button'}}]:
            with self.subTest(cfg=cfg):
                with self.assertRaises(ValueError): load_config(cfg)

    def test_layout_types_and_order(self):
        for value,expected in [(0,None),(1,c.GUID_HORIZONTAL),(2,c.GUID_VERTICAL),(3,c.GUID_GRID)]:
            with self.subTest(value=value):
                data=[node(children=[{'__id__':2},{'__id__':1}],components=[{'__id__':3}]),node('First',{'__id__':0}),node('Second',{'__id__':0}),{'__type__':'cc.Layout','node':{'__id__':0},'_N$layoutType':value}]
                self.save(data); self.run_conversion(overwrite=True); s=self.output.read_text()
                self.assertLess(s.index('m_Name: "Second"'),s.index('m_Name: "First"'))
                if expected: self.assertIn(expected,s)
                else:
                    for g in [c.GUID_HORIZONTAL,c.GUID_VERTICAL,c.GUID_GRID]: self.assertNotIn(g,s)

    def test_commit_failure_rolls_back(self):
        a=self.root/'a'; b=self.root/'b'; a.write_bytes(b'old')
        real=c.os.replace; calls=[]
        def replace(src,dst):
            calls.append(dst)
            if len(calls)==2: raise OSError('injected failure')
            return real(src,dst)
        with patch.object(c.os,'replace',side_effect=replace):
            with self.assertRaises(OSError): c.commit_writes({a:b'new',b:b'created'},{a:b'old',b:None})
        self.assertEqual(a.read_bytes(),b'old'); self.assertFalse(b.exists())

    def test_cli_failure_and_report(self):
        self.save({'bad':True}); report=self.root/'report.json'
        result=subprocess.run([sys.executable,str(ROOT/'scripts/convert_prefabs.py'),'--input',str(self.input),'--output',str(self.output),'--cocos-sprites',str(self.csprites),'--unity-textures',str(self.textures),'--report',str(report)],capture_output=True,text=True)
        self.assertEqual(result.returncode,1); self.assertEqual(json.loads(report.read_text())['status'],'failed'); self.assertFalse(self.output.exists())

    def test_unique_filename_fallback_is_opt_in(self):
        meta=self.sprite(path='module/panel.png'); moved=self.textures/'panel.png.meta'; meta.rename(moved); (self.textures/'module/panel.png').rename(self.textures/'panel.png')
        self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'ambiguous'): self.run_conversion()
        report=self.run_conversion(config={'allow_unique_filename_fallback':True})
        self.assertEqual(report['diagnostics'][0]['kind'],'unique_filename_fallback')

    def test_duplicate_resource_uuid_fails(self):
        self.sprite('u','a.png',G1); self.sprite('u','b.png',G2); self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'Duplicate source UUID'): self.run_conversion()

    def test_child_rotation_preserved(self):
        self.save([node(children=[{'__id__':1}]),node('Child',{'__id__':0},trs=[1,2,0,0,0,1,0,1,1,1])])
        self.run_conversion(); self.assertIn('m_LocalRotation: {x: 0.0, y: 0.0, z: 1.0, w: 0.0}',self.output.read_text())

    def test_report_cannot_overwrite_source_or_config(self):
        before=self.input.read_bytes()
        result=subprocess.run([sys.executable,str(ROOT/'scripts/convert_prefabs.py'),'--input',str(self.input),'--output',str(self.output),'--cocos-sprites',str(self.csprites),'--unity-textures',str(self.textures),'--report',str(self.input)],capture_output=True,text=True)
        self.assertEqual(result.returncode,1); self.assertEqual(self.input.read_bytes(),before)

    def test_configuration_file_and_duplicate_keys(self):
        cfg=self.root/'project.json'; cfg.write_text('{"root_position":"zero"}')
        self.assertEqual(load_config(cfg)['root_position'],'zero')
        cfg.write_text('{"root_position":"zero","root_position":"preserve"}')
        with self.assertRaisesRegex(ValueError,'Duplicate JSON key'): load_config(cfg)

    def test_multiple_metadata_preserves_crlf(self):
        meta=self.sprite(multiple=True); meta.write_bytes(meta.read_bytes().replace(b'\n',b'\r\n'))
        self.save(self.sprite_data()); self.run_conversion()
        self.assertNotIn(b'\n',meta.read_bytes().replace(b'\r\n',b''))

    def test_prefab_script_mapping(self):
        self.run_conversion(config={'prefab_scripts':{'View.prefab':G2}})
        self.assertIn('guid: '+G2,self.output.read_text())

    def test_script_conventions_recorded_for_agent(self):
        report=self.run_conversion(config={'script_conventions':{'view_base':'ProjectPanel','initialize':'Initialize'}})
        self.assertEqual(report['config']['script_conventions']['view_base'],'ProjectPanel')
        self.assertEqual(report['config']['font']['guid'],c.GUID_FONT)

    def test_output_case_collision_fails_before_writing(self):
        self.input.unlink(); self.save([node()],self.src/'A.prefab')
        # Inject case-sensitive discovery so this planner check also runs on macOS APFS.
        with patch.object(Path,'rglob',return_value=[self.src.resolve()/'A.prefab',self.src.resolve()/'a.prefab']):
            with self.assertRaisesRegex(ValueError,'collision'):
                c.convert_batch(self.src,self.output.parent,self.csprites,self.textures)
        self.assertFalse(self.output.parent.exists())

    def test_quoted_sprite_names_and_secondary_textures(self):
        from migration_support import sprite_entries
        text="spriteSheet:\n  sprites:\n  - serializedVersion: 2\n    name: 'panel: main'\n    internalID: 321\n    border: {x: 0, y: 0, z: 0, w: 0}\n  secondaryTextures:\n  - name: Normal\n    texture: {fileID: 0}\n"
        self.assertEqual(sprite_entries(text),{'panel: main':321})
        edited=c._set_sprite_entry_border(text,'panel: main',(1,2,3,4))
        self.assertIn('border: {x: 1, y: 2, z: 3, w: 4}',edited)
        self.assertIn('  - name: Normal',edited)

    def test_target_internal_id_conflict(self):
        self.sprite(multiple=True,internal=123); self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'conflicts'):
            self.run_conversion(config={'resources':{'u':{'path':'panel.png','file_id':456}}})
        self.assertFalse(self.output.exists())

    def test_missing_sprite_uuid_and_non_sprite_target(self):
        self.save(self.sprite_data())
        with self.assertRaisesRegex(ValueError,'Unresolved'): self.run_conversion()
        meta=self.sprite(); meta.write_text(meta.read_text().replace('spriteMode: 1','spriteMode: 0'))
        with self.assertRaisesRegex(ValueError,'not a Sprite'): self.run_conversion()

    def test_only_used_texture_border_updated(self):
        self.sprite(); other=self.sprite('other','other.png',G2); before=other.read_bytes()
        self.save(self.sprite_data()); self.run_conversion(); self.assertEqual(other.read_bytes(),before)

    def test_concurrent_output_creation_is_not_overwritten(self):
        self.sprite(); self.save(self.sprite_data()); real=c.convert_prefab
        def render(*args,**kwargs):
            result=real(*args,**kwargs); self.output.parent.mkdir(exist_ok=True); self.output.write_text('user change'); return result
        with patch.object(c,'convert_prefab',side_effect=render):
            with self.assertRaisesRegex(ValueError,'File changed'): self.run_conversion()
        self.assertEqual(self.output.read_text(),'user change')
        self.assertIn('spriteBorder: {x: 0, y: 0, z: 0, w: 0}',(self.textures/'panel.png.meta').read_text())

    def test_slider_fill_rect_and_text_serialization(self):
        data=[node(components=[{'__id__':3}],children=[{'__id__':1},{'__id__':2}]),node('Fill',{'__id__':0},components=[{'__id__':4}]),node('Label',{'__id__':0},components=[{'__id__':5}]),{'__type__':'cc.Slider','node':{'__id__':0},'_N$barSprite':{'__id__':4},'_N$progress':.5},{'__type__':'cc.Sprite','node':{'__id__':1}},{'__type__':'cc.Label','node':{'__id__':2},'_string':'line1\n"line2"','_fontSize':24}]
        self.save(data); self.run_conversion(); out=self.output.read_text()
        self.assertIn('m_Type: 3',out); self.assertIn('m_SizeDelta: {x: -6, y: -6}',out)
        self.assertIn('m_AnchorMax: {x: 1, y: 1}',out); self.assertIn('m_Value: 0.5',out)
        self.assertIn('m_MaxSize: 24',out); self.assertIn('m_RichText: 0',out)
        self.assertIn('m_Text: "line1\\n\\"line2\\""',out)
        declared=set(re.findall(r'^--- !u!\d+ &(\d+)',out,re.M))
        for value in re.findall(r'component: \{fileID: (\d+)\}',out): self.assertIn(value,declared)

    def test_invalid_component_scalar_rejected(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'cc.Label','node':{'__id__':0},'_fontSize':'large'}])
        with self.assertRaisesRegex(ValueError,'numeric'): self.run_conversion()
        self.assertFalse(self.output.exists())

    def test_texture_metadata_without_asset_rejected(self):
        self.sprite(); self.save(self.sprite_data()); (self.textures/'panel.png').unlink()
        with self.assertRaisesRegex(ValueError,'Missing Unity texture asset'): self.run_conversion()
        self.assertFalse(self.output.exists())

    def test_multiple_source_frames_cannot_collapse_implicitly(self):
        meta=self.sprite(border=(0,0,0,0))
        source_meta=self.csprites/'panel.png.meta'
        value=json.loads(source_meta.read_text()); value['subMetas']['other']={'uuid':'v'}; source_meta.write_text(json.dumps(value))
        data=[node(children=[{'__id__':1},{'__id__':2}]),node('A',{'__id__':0},components=[{'__id__':3}]),node('B',{'__id__':0},components=[{'__id__':4}]),{'__type__':'cc.Sprite','node':{'__id__':1},'_spriteFrame':{'__uuid__':'u'}},{'__type__':'cc.Sprite','node':{'__id__':2},'_spriteFrame':{'__uuid__':'v'}}]
        self.save(data)
        with self.assertRaisesRegex(ValueError,'collapse'): self.run_conversion()
        self.run_conversion(config={'resources':{'u':{'path':'panel.png'},'v':{'path':'panel.png'}}})
        self.assertTrue(self.output.exists())

    def test_batch_output_cannot_be_inside_source(self):
        with self.assertRaisesRegex(ValueError,'outside the source'):
            c.convert_batch(self.src,self.src/'out',self.csprites,self.textures)
        with self.assertRaisesRegex(ValueError,'outside the source'):
            c.convert_batch(self.src,self.src.parent/'INPUT'/'out',self.csprites,self.textures)
        self.assertFalse((self.src/'out').exists())

    def test_unused_regular_texture_does_not_block_sprites(self):
        self.sprite(); self.sprite('unused','spine.png',G2)
        meta=self.textures/'spine.png.meta'; meta.write_text(meta.read_text().replace('spriteMode: 1','spriteMode: 0'))
        self.save(self.sprite_data()); self.run_conversion(); self.assertTrue(self.output.exists())

    def test_warn_skips_unknown_component_payload_validation(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'custom.Widget','node':{'__id__':0},'horizontal':'custom value'}])
        self.assertTrue(self.run_conversion(unknown_components='warn')['lossy'])

    def test_prefab_script_paths_normalized(self):
        self.run_conversion(config={'prefab_scripts':{'./View.prefab':G2}})
        self.assertIn('guid: '+G2,self.output.read_text())
        with self.assertRaisesRegex(ValueError,'Duplicate normalized'):
            load_config({'prefab_scripts':{'./View.prefab':G1,'View.prefab':G2}})

    def test_empty_inline_config_array_is_invalid(self):
        with self.assertRaises(ValueError): load_config([])

    def test_minimum_signed_file_id(self):
        self.assertEqual(load_config({'font':{'file_id':-(2**63)}})['font']['file_id'],-(2**63))

    def test_wrong_control_reference_type_fails(self):
        self.save([node(components=[{'__id__':1}]),{'__type__':'cc.ScrollView','node':{'__id__':0},'content':{'__id__':1}}])
        with self.assertRaisesRegex(ValueError,'reference type'): self.run_conversion()
        self.assertFalse(self.output.exists())

    def test_reused_report_has_no_stale_success_fields(self):
        report=self.run_conversion(); self.save({'bad':True})
        with self.assertRaises(ValueError): self.run_conversion(report=report,overwrite=True)
        self.assertNotIn('resources',report); self.assertNotIn('lossy',report)

    def test_texture_guid_bom_preserved(self):
        meta=self.sprite(); meta.write_bytes(b'\xef\xbb\xbf'+('guid: '+G1+'\nspriteMode: 1\nspriteBorder: {x: 0, y: 0, z: 0, w: 0}\n').encode())
        self.save(self.sprite_data()); self.run_conversion()
        self.assertTrue(meta.read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn('guid: '+G1,self.output.read_text())

    def test_invalid_report_parent_blocks_asset_writes(self):
        parent=self.root/'block'; parent.write_text('file')
        result=subprocess.run([sys.executable,str(ROOT/'scripts/convert_prefabs.py'),'--input',str(self.input),'--output',str(self.output),'--cocos-sprites',str(self.csprites),'--unity-textures',str(self.textures),'--report',str(parent/'report.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,1); self.assertEqual(json.loads(result.stdout)['status'],'failed')
        self.assertFalse(self.output.exists())

    def test_report_race_does_not_overwrite_new_file(self):
        report=self.root/'race.json'; real=c.run_conversion
        def convert(*args,**kwargs):
            result=real(*args,**kwargs); report.write_text('user report'); return result
        argv=['convert','--input',str(self.input),'--output',str(self.output),'--cocos-sprites',str(self.csprites),'--unity-textures',str(self.textures),'--report',str(report)]
        stdout=io.StringIO()
        with patch.object(sys,'argv',argv),patch.object(c,'run_conversion',side_effect=convert),contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(io.StringIO()):
            code=c.main()
        self.assertEqual(code,1); self.assertEqual(report.read_text(),'user report')
        payload=json.loads(stdout.getvalue()); self.assertEqual(payload['status'],'converted'); self.assertIn('report_error',payload)
        self.assertTrue(self.output.exists())

    def test_alias_cannot_remap_serialization_records(self):
        with self.assertRaises(ValueError): load_config({'component_aliases':{'cc.Node':'cc.Sprite'}})

    def test_legacy_control_bindings_remain_valid(self):
        cases=[('cc.ScrollView',c.GUID_SCROLLRECT,['m_Content','m_Viewport']),('cc.Slider',c.GUID_SLIDER,['m_FillRect','m_HandleRect']),('cc.ProgressBar',c.GUID_SLIDER,['m_FillRect','m_HandleRect']),('cc.EditBox',c.GUID_INPUTFIELD,['m_TargetGraphic','m_TextComponent','m_Placeholder'])]
        for kind,guid,fields in cases:
            with self.subTest(kind=kind):
                control={'__type__':kind,'node':{'__id__':0}}
                data=[node(components=[{'__id__':3}],children=[{'__id__':1},{'__id__':2}]),node('Image',{'__id__':0},components=[{'__id__':4}]),node('Text',{'__id__':0},components=[{'__id__':5}]),control,{'__type__':'cc.Sprite','node':{'__id__':1}},{'__type__':'cc.Label','node':{'__id__':2},'_string':'Text'}]
                if kind=='cc.ScrollView':control['content']={'__id__':1}
                elif kind=='cc.EditBox':control.update({'_N$background':{'__id__':4},'_N$textLabel':{'__id__':5},'_N$placeholderLabel':{'__id__':5}})
                else:control.update({'_N$barSprite':{'__id__':4},'_N$handle':{'__id__':4}})
                self.save(data); self.run_conversion(overwrite=True)
                docs=dict(re.findall(r'^--- !u!\d+ &(\d+)\n(.*?)(?=^---|\Z)',self.output.read_text(),re.M|re.S))
                component=next(text for text in docs.values() if 'guid: '+guid in text)
                for field in fields:
                    target=re.search(re.escape(field)+r': \{fileID: (\d+)\}',component).group(1)
                    self.assertNotEqual(target,'0'); self.assertIn(target,docs)
                    expected_type='MonoBehaviour:' if kind=='cc.EditBox' else 'RectTransform:'
                    self.assertTrue(docs[target].startswith(expected_type))

    def test_invalid_sprite_frame_shape_rejected(self):
        for value in [0,[],False,{'__uuid__':''},{'__id__':0}]:
            with self.subTest(value=value):
                data=self.sprite_data(); data[1]['_spriteFrame']=value; self.save(data)
                with self.assertRaisesRegex(ValueError,'SpriteFrame'): self.run_conversion()
                self.assertFalse(self.output.exists())

    def test_name_file_id_table(self):
        self.assertEqual(c.unity_resources(self.textures),{})
        from migration_support import sprite_entries
        self.assertEqual(sprite_entries('nameFileIdTable:\n  panel: 321\n'),{'panel':321})


if __name__=='__main__': unittest.main()
