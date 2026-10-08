"""Separate assembly contracts, fit geometry, and straight insertion regressions."""
import contextlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from test_geometry import export, triangles, surfaces


class SplitExportTests(unittest.TestCase):
    def test_supported_modes_and_independent_clearance(self):
        keys, _ = export.load_keys(export.ROOT/'configs/split.json')
        self.assertEqual(len(keys), 12)
        for p in keys.values():
            self.assertEqual(set(export.export_parts('key', p)), {'shell','carrier'})
        self.assertEqual(keys['clearance-010']['socket_fit'], keys['clearance-020']['socket_fit'])
        self.assertNotEqual(keys['clearance-010']['assembly_clearance'], keys['clearance-020']['assembly_clearance'])
        for changes in ({'construction':'other'}, {'legend_mode':'insert'},
                        {'construction':'split','legend_mode':'multicolor'},
                        {'construction':'split','carrier_thickness':2,'roof':2.5},
                        {'assembly_clearance':0}, {'glue_gap':.5}, {'bridge_width':.4},
                        {'bridge_width':.8,'bridge_pitch':1},
                        {'construction':'split','legend_mode':'insert','legend_size':5},
                        {'construction':'split','legend_mode':'insert','legend_size':1,'legend_width':1,'legend_x':4,'legend_y':4.3}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                export.validate(export.DEFAULTS | changes)

    def test_export_manifest_preview_and_atomic_pair_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            def render(executable, params, destination):
                destination.write_text(params['part'])
                return {'closed':True}, ''
            args=['--config',str(export.ROOT/'configs/split.json'),'--keys','window-o','--output',str(folder)]
            with patch.object(export,'find_openscad',return_value='openscad'), \
                 patch.object(export.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'test','')), \
                 patch.object(export,'render',side_effect=render), \
                 patch.object(export, "write_3mf", side_effect=lambda dest, parts, name: dest.write_text(name)), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(export.main(args),0)
            entry=json.loads((folder/'manifest.json').read_text())['keys']['window-o']
            self.assertIn('Print separately',entry['import'])
            preview=folder/entry['assembly_preview']
            self.assertIn('rotate([-180,0,0])',preview.read_text())
            old={p.name:p.read_bytes() for p in folder.iterdir()}
            def fail_carrier(executable, params, destination):
                if params['part']=='carrier':raise ValueError('carrier failed')
                return render(executable,params,destination)
            with patch.object(export,'find_openscad',return_value='openscad'), \
                 patch.object(export.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'test','')), \
                 patch.object(export,'render',side_effect=fail_carrier), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(export.main(args+['--force']),1)
            self.assertEqual(old,{p.name:p.read_bytes() for p in folder.iterdir()})


@unittest.skipUnless(os.environ.get('KEYCAP_RENDER_TESTS')=='1','Set KEYCAP_RENDER_TESTS=1')
class SplitGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='keycap-split-tests-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder=Path(cls.temp.name)
        cls.keys,_=export.load_keys(export.ROOT/'configs/split.json')
        cls.metrics={};cls.models={}
        for key in ('insert-o','window-o','clearance-010','clearance-020'):
            for role in (('shell','carrier') if key=='insert-o' else ('carrier',)):
                p=cls.keys[key] | {'orientation':'upright','part':role}
                path=cls.folder/f'{key}.{role}.stl'
                cls.metrics[key,role],_=export.render(export.find_openscad(),p,path)
                cls.models[key,role]=triangles(path)
        for key in ('insert-o','window-o'):
            path=cls.folder/f'{key}.print.stl'
            cls.metrics[key,'print'],_=export.render(export.find_openscad(),cls.keys[key] | {'part':'carrier'},path)
        p=cls.keys['insert-o'] | {'construction':'single','legend_mode':'blank','orientation':'upright'}
        path=cls.folder/'blank.stl'
        _,_=export.render(export.find_openscad(),p,path)
        cls.blank=triangles(path)

    def test_flush_posts_open_windows_and_independent_socket_fit(self):
        p=self.keys['insert-o']
        split_z=p['height']-p['dish_depth']-abs(math.tan(math.radians(p['top_tilt'])))*p['top_depth']/2-p['roof']
        posts=0;gaps=0
        for i in range(-20,21):
            for j in range(-20,21):
                x,y=i*.15+.013,j*.15+.017
                shell=surfaces(self.models['insert-o','shell'],x,y)
                if shell:continue
                carrier=surfaces(self.models['insert-o','carrier'],x,y)
                window=surfaces(self.models['window-o','carrier'],x,y)
                self.assertTrue(window,'Windows must have backing')
                self.assertAlmostEqual(window[-1],split_z-p['glue_gap'],delta=.002)
                if carrier[-1]>split_z+.1:
                    self.assertAlmostEqual(carrier[-1],surfaces(self.blank,x,y)[-1],delta=.002)
                    posts+=1
                else:gaps+=1
        self.assertGreater(posts,5)
        self.assertGreater(gaps,5,'Per-side glue clearance must leave an actual gap')
        for key in ('clearance-010','clearance-020'):
            mesh=self.models[key,'carrier']
            self.assertAlmostEqual(surfaces(mesh,.1,.1)[0],p['socket_depth'],delta=.002)
        self.assertAlmostEqual(self.metrics['clearance-010','carrier']['bounds_mm'][1][0]-self.metrics['clearance-020','carrier']['bounds_mm'][1][0],.1,delta=.002)

    def test_print_orientations_are_grounded_and_preserve_volume(self):
        for key in ('insert-o','window-o'):
            with self.subTest(key=key):
                self.assertEqual(self.metrics[key,'print']['components'],1)
                self.assertAlmostEqual(self.metrics[key,'print']['bounds_mm'][0][2],0,delta=.002)
                self.assertAlmostEqual(self.metrics[key,'print']['volume_mm3'],self.metrics[key,'carrier']['volume_mm3'],delta=.005)

    def test_straight_insertion_has_no_intersections(self):
        shell=(self.folder/'insert-o.shell.stl').as_posix()
        carrier=(self.folder/'insert-o.carrier.stl').as_posix()
        scene=self.folder/'insertion.scad'
        scene.write_text(f'intersection() {{ import("{shell}"); union() {{ for(z=[-12,-6,-2,-0.2]) translate([0,0,z]) import("{carrier}"); }} }}')
        result=subprocess.run([export.find_openscad(),'-o',str(self.folder/'collision.stl'),str(scene)],capture_output=True,text=True,timeout=180)
        self.assertIn('Current top level object is empty',result.stdout+result.stderr)
        self.assertFalse((self.folder/'collision.stl').exists())
        # Seating stops intentionally touch the roof. CGAL may export this
        # zero-thickness contact sheet instead of reporting an empty object.
        scene.write_text(f'intersection() {{ import("{shell}"); import("{carrier}"); }}')
        result=subprocess.run([export.find_openscad(),'--export-format','binstl','-o',str(self.folder/'seated.stl'),str(scene)],capture_output=True,text=True,timeout=180)
        seated=self.folder/'seated.stl'
        if seated.exists():
            points=[v for tri in triangles(seated) for v in tri]
            self.assertTrue(points)
            self.assertLess(max(v[2] for v in points)-min(v[2] for v in points),.002)
        else:
            self.assertIn('Current top level object is empty',result.stdout+result.stderr)

    def test_unbridged_enclosed_island_is_rejected(self):
        p=self.keys['insert-o'] | {'bridge_width':0,'part':'shell'}
        with self.assertRaisesRegex(ValueError,'stencil bridges'):
            export.render(export.find_openscad(),p,self.folder/'unbridged.stl')

    def test_erased_insert_is_rejected(self):
        p=self.keys['insert-o'] | {'legend_size':.2,'part':'carrier'}
        with self.assertRaisesRegex(ValueError,'Insert vanished'):
            export.render(export.find_openscad(),p,self.folder/'erased.stl')

    def test_erased_window_is_rejected_and_visible_window_still_exports(self):
        p=self.keys['window-i'] | {'part':'shell'}
        for orientation in ('front', 'upright'):
            with self.subTest(orientation=orientation):
                visible=p | {'orientation':orientation}
                export.render(export.find_openscad(),visible,self.folder/f'window-{orientation}.stl')
                erased=visible | {'bridge_width':1.2, 'bridge_pitch':2.4}
                export.validate({k:v for k,v in erased.items() if k!='part'})
                with self.assertRaisesRegex(ValueError,'Window vanished'):
                    export.render(export.find_openscad(),erased,self.folder/f'erased-window-{orientation}.stl')
