"""ANSI layout, row resolution, wide mounts, and text regressions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from test_geometry import export, triangles, surfaces


class LayoutTests(unittest.TestCase):
    def test_ansi_inventory_and_mounts(self):
        keys, _ = export.load_keys(export.ROOT / 'configs/ansi104.json')
        self.assertEqual(len(keys), 104)
        self.assertEqual([sum(p['row'] == r for p in keys.values()) for r in range(6)], [16,21,21,16,17,13])
        self.assertEqual(keys['space']['width_u'], 6.25)
        self.assertEqual(keys['space']['stabilizer_spacing'], 100)
        self.assertEqual(keys['space']['dish_depth'], 0)
        for name in ('num-plus', 'num-enter'):
            self.assertEqual((keys[name]['width_u'], keys[name]['depth_u'], keys[name]['stabilizer_axis']), (1,2,'y'))
        for name in ('backspace', 'enter', 'shift-left', 'shift-right', 'num-0'):
            self.assertEqual(keys[name]['stabilizer_spacing'], 23.8)
        self.assertEqual(keys['a']['height'], 9.4)
        self.assertNotEqual(keys['q']['height'], keys['a']['height'])
        self.assertTrue(all(p['legend_mode'] == 'blank' or p['legend'].strip() for p in keys.values()))

    def test_row_precedence_and_expected_count(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder/'profile.json').write_text(json.dumps({'settings':{'height':10},'rows':{'1':{'height':11},'3':{'height':9}}}))
            data = {'schema_version':1,'profile':'profile.json','settings':{'row':1},'expected_count':2,
                    'keys':[{'id':'one'},{'id':'three','settings':{'row':3,'height':9.4}}]}
            path = folder/'batch.json';path.write_text(json.dumps(data))
            keys,_ = export.load_keys(path)
            self.assertEqual(keys['one']['height'],11)
            self.assertEqual(keys['three']['height'],9.4)
            data['settings']['height']=12;path.write_text(json.dumps(data))
            self.assertEqual(export.load_keys(path)[0]['one']['height'],12)
            data['expected_count']=104;path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'count'):export.load_keys(path)
            data['expected_count']=2;data['settings']['row']=2;path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'no row'):export.load_keys(path)

    def test_geometry_guards(self):
        for overrides in ({'width_u':1.1},{'depth_u':2,'width_u':2},{'stabilizer_spacing':23.8},
                          {'width_u':2,'stabilizer_spacing':5}, {'width_u':2,'stabilizer_spacing':23.8,'stabilizer_fit':1},
                          {'legend':'Enter'}, {'legend':'Enter','legend_width':20}, {'legend':'→','legend_width':5}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                export.validate(export.DEFAULTS | overrides)
        export.validate(export.DEFAULTS | {'width_u':2.25,'stabilizer_spacing':23.8,'legend':'Enter','legend_width':15,'legend_size':2.8})


@unittest.skipUnless(os.environ.get('KEYCAP_RENDER_TESTS') == '1', 'Set KEYCAP_RENDER_TESTS=1')
class WideGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='keycap-wide-tests-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder=Path(cls.temp.name)
        keys,_=export.load_keys(export.ROOT/'configs/ansi104.json')
        cls.keys={k:keys[k] for k in ('enter','space','num-enter')}
        cls.meshes={};cls.metrics={}
        for name,p in cls.keys.items():
            path=cls.folder/f'{name}.stl'
            cls.metrics[name],_=export.render(export.find_openscad(),p | {'orientation':'upright'},path)
            cls.meshes[name]=triangles(path)
        p=cls.keys['enter'] | {'legend_mode':'multicolor','roof':2,'legend_depth':1.2,'orientation':'upright'}
        for part in ('body','legend'):
            path=cls.folder/f'color.{part}.stl'
            cls.metrics[part],_=export.render(export.find_openscad(),p | {'part':part},path)
            cls.meshes[part]=triangles(path)
        path=cls.folder/'color.blank.stl'
        cls.metrics['blank'],_=export.render(export.find_openscad(),p | {'legend_mode':'blank'},path)

    def test_outer_size_mount_centers_and_blind_depth(self):
        for name,p in self.keys.items():
            with self.subTest(key=name):
                lo,hi=self.metrics[name]['bounds_mm']
                self.assertAlmostEqual(hi[0]-lo[0],p['base_width']+(p['width_u']-1)*p['key_pitch'],places=3)
                self.assertAlmostEqual(hi[1]-lo[1],p['base_depth']+(p['depth_u']-1)*p['key_pitch'],places=3)
                for offset in (-p['stabilizer_spacing']/2,0,p['stabilizer_spacing']/2):
                    x,y=(offset,0) if p['stabilizer_axis']=='x' else (0,offset)
                    hits=surfaces(self.meshes[name],x+.1,y+.1)
                    self.assertAlmostEqual(hits[0],p['socket_depth'],places=3)
                    solid=surfaces(self.meshes[name],x+1.8,y+1.8)
                    self.assertAlmostEqual(solid[0],0,places=3)
                self.assertEqual(self.metrics[name]['components'],1)

    def test_text_materials_share_surface_and_volume(self):
        self.assertAlmostEqual(self.metrics['body']['volume_mm3']+self.metrics['legend']['volume_mm3'],self.metrics['blank']['volume_mm3'],delta=.005)
        self.assertGreater(self.metrics['legend']['components'],1)
        hits=0
        for i in range(-30,31):
            for j in range(-5,6):
                x,y=i*.25+.013,j*.25+.011
                color=surfaces(self.meshes['legend'],x,y)
                if color:
                    body=surfaces(self.meshes['body'],x,y)
                    self.assertAlmostEqual(body[-1],color[0],delta=.002)
                    self.assertAlmostEqual(color[-1]-color[0],1.2,delta=.002)
                    hits+=1
        self.assertGreater(hits,10)
