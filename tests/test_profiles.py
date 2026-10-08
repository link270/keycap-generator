"""Profile resolution and actual configurable surface regressions."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import export
from test_geometry import triangles, surfaces


class ProfileTests(unittest.TestCase):
    def test_all_presets_resolve_complete_layout_and_keep_key_overrides(self):
        for name in ('cherry-like', 'osa-like', 'uniform-spherical', 'custom-example'):
            with self.subTest(profile=name):
                path = export.resolve_profile(name)
                keys, source = export.load_keys(export.ROOT/'configs/ansi104.json', path)
                self.assertEqual(source, path)
                self.assertEqual(len(keys), 104)
                self.assertEqual(keys['space']['dish_depth'], 0)
                self.assertEqual(keys['space']['stabilizer_spacing'], 100)
                self.assertEqual(keys['num-enter']['top_tilt'], 0)
                self.assertEqual(keys['num-enter']['height'], 10.2)
                self.assertEqual(keys['a']['dish_shape'], 'cylindrical' if name == 'cherry-like' else 'spherical')
        keys, _ = export.load_keys(export.ROOT/'configs/customization.json')
        self.assertEqual(len(keys), 11)
        self.assertEqual(keys['row-0']['height'], 12)
        self.assertEqual(keys['row-3']['height'], 10.4)

    def test_custom_profile_precedence_and_explicit_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'my profile.json'
            path.write_text(json.dumps({'settings': {'wall':1.3}, 'rows':{'3':{'wall':1.4}}}))
            config = Path(folder)/'batch.json'
            config.write_text(json.dumps({'schema_version':1, 'profile':'missing.json', 'settings':{'wall':1.5}, 'keys':[{'id':'a','settings':{'wall':1.6}}, {'id':'b'}]}))
            keys, source = export.load_keys(config, export.resolve_profile(str(path)))
            self.assertEqual(source, path)
            self.assertEqual(keys['a']['wall'], 1.6)
            self.assertEqual(keys['b']['wall'], 1.5)
            with self.assertRaisesRegex(ValueError, 'Profile has no row'):
                export.load_keys(export.ROOT/'configs/ansi104.json', path)
            path.write_text(json.dumps({'settings':{'dish_shap':'spherical'}, 'rows':{'3':{}}}))
            with self.assertRaisesRegex(ValueError, 'unknown fields'):
                export.load_keys(config, path)

    def test_guards_for_shapes_relief_and_keyed_pocket(self):
        for changes in ({'dish_shape':'unknown'}, {'corner_shape':'unknown'}, {'dish_shape':'spherical','dish_depth':4},
                        {'legend_height':0}, {'legend_height':1.3}, {'construction':'split','corner_radius':2}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                export.validate(export.DEFAULTS | changes)
        export.validate(export.DEFAULTS | {'legend_mode':'raised', 'roof':.8})
        with self.assertRaisesRegex(ValueError, 'backing'):
            export.validate(export.DEFAULTS | {'legend_mode':'recessed', 'roof':.8})

    def test_cli_profile_and_raised_override(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = export.main(['--config',str(export.ROOT/'configs/ansi104.json'), '--profile','osa-like','--legend-mode','raised','--keys','a','space','--dry-run'])
        self.assertEqual(result, 0)
        self.assertIn('a: raised', output.getvalue())
        self.assertIn('space: blank', output.getvalue())


@unittest.skipUnless(os.environ.get('KEYCAP_RENDER_TESTS') == '1', 'Set KEYCAP_RENDER_TESTS=1')
class ProfileGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='keycap-profile-tests-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.models, cls.metrics = {}, {}
        base = export.DEFAULTS | {'dish_shape':'spherical','legend_mode':'blank','top_tilt':0,'orientation':'upright','height':10.4,'roof':2}
        cases = {'sphere':{}, 'cylinder':{'dish_shape':'cylindrical'}, 'flat':{'dish_depth':0},
                 'chamfer':{'corner_shape':'chamfered'}, 'raised':{'legend_mode':'raised'},
                 'front':{'legend_mode':'raised','corner_shape':'chamfered','orientation':'front'},
                 'split-raised':{'construction':'split','legend_mode':'raised','part':'shell','orientation':'front'},
                 'insert':{'construction':'split','legend_mode':'insert','part':'carrier','legend_size':4,'bridge_width':.8},
                 'body':{'legend_mode':'multicolor','legend_depth':1.2,'part':'body'},
                 'legend':{'legend_mode':'multicolor','legend_depth':1.2,'part':'legend'}}
        for name, change in cases.items():
            path = Path(cls.temp.name)/f'{name}.stl'
            p = base | change
            export.validate({k:v for k,v in p.items() if k != 'part'})
            cls.metrics[name], _ = export.render(export.find_openscad(), p, path)
            cls.models[name] = triangles(path)

    def test_spherical_curvature_and_roof_thickness(self):
        sphere, cylinder = self.models['sphere'], self.models['cylinder']
        center = surfaces(sphere,.013,.017)[-1]
        self.assertAlmostEqual(center, 10.4-.7, delta=.003)
        self.assertGreater(surfaces(sphere,.013,4)[-1]-center, .09)
        self.assertAlmostEqual(surfaces(sphere,.013,4)[-1], surfaces(sphere,4,.013)[-1], delta=.003)
        self.assertAlmostEqual(surfaces(cylinder,.013,4)[-1], surfaces(cylinder,.013,.017)[-1], delta=.002)
        for name in ('sphere','chamfer','flat'):
            heights = surfaces(self.models[name],4,.017)
            self.assertEqual(len(heights),2)
            self.assertAlmostEqual(heights[-1]-heights[0],2,delta=.003)
        self.assertAlmostEqual(surfaces(self.models['flat'],4,.017)[-1],10.4,delta=.002)

    def test_raised_legend_adds_relief_without_cutting_backing(self):
        hits=0
        for x in (-1.5,-.75,.013,.75,1.5):
            for y in (-1.5,-.75,.017,.75,1.5):
                original=surfaces(self.models['sphere'],x,y)
                raised=surfaces(self.models['raised'],x,y)
                self.assertEqual(original[:-1],raised[:-1])
                delta=raised[-1]-original[-1]
                self.assertTrue(abs(delta)<.003 or abs(delta-.6)<.003,delta)
                hits += delta>.5
        self.assertGreater(hits,0)
        self.assertGreater(self.metrics['raised']['volume_mm3'],self.metrics['sphere']['volume_mm3'])
        self.assertEqual(self.metrics['front']['components'],1)
        self.assertAlmostEqual(self.metrics['front']['bounds_mm'][0][2],0,delta=.002)

    def test_split_modes_accept_new_surface_and_relief(self):
        self.assertEqual(self.metrics['split-raised']['components'],1)
        self.assertAlmostEqual(self.metrics['split-raised']['bounds_mm'][0][2],0,delta=.002)
        self.assertEqual(self.metrics['insert']['components'],1)
        self.assertGreater(self.metrics['insert']['bounds_mm'][1][2],9.6)

    def test_chamfer_retains_dimensions_and_changes_corner(self):
        for bound in (0,1):
            self.assertEqual(self.metrics['chamfer']['bounds_mm'][bound][:2],self.metrics['sphere']['bounds_mm'][bound][:2])
        self.assertLess(self.metrics['chamfer']['volume_mm3'],self.metrics['sphere']['volume_mm3'])
        self.assertTrue(surfaces(self.models['sphere'],8.8,8.8))
        self.assertFalse(surfaces(self.models['chamfer'],8.8,8.8))

    def test_spherical_material_volumes_remain_complementary(self):
        self.assertAlmostEqual(self.metrics['body']['volume_mm3']+self.metrics['legend']['volume_mm3'],self.metrics['sphere']['volume_mm3'],delta=.005)
        hits=0
        for x in (-1.5,-.75,.013,.75,1.5):
            for y in (-1.5,-.75,.017,.75,1.5):
                color=surfaces(self.models['legend'],x,y)
                if color:
                    shell=surfaces(self.models['body'],x,y)
                    self.assertAlmostEqual(color[0],shell[-1],delta=.003)
                    self.assertAlmostEqual(color[-1],surfaces(self.models['sphere'],x,y)[-1],delta=.003)
                    self.assertAlmostEqual(color[-1]-color[0],1.2,delta=.003)
                    hits+=1
        self.assertGreater(hits,0)
