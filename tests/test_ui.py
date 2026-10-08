"""Configuration persistence, editor interaction, and opt-in real GUI jobs."""
from copy import deepcopy
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import export
from ui_model import Document, export_job, parse_fields, preview_job


class DocumentTests(unittest.TestCase):
    def test_shared_resolution_matches_cli(self):
        for path in (export.ROOT/'configs').glob('*.json'):
            with self.subTest(config=path.name):
                doc = Document(path)
                self.assertEqual(doc.resolved(), export.load_keys(path)[0])

    def test_edits_are_transactional_and_only_selected_fields_change(self):
        doc = Document(export.ROOT/'configs/calibration.json')
        original = doc.resolved()
        doc.edit(['fit-000', 'fit-010'], {'legend_mode':'raised'})
        for key, before in original.items():
            expected = before | {'legend_mode':'raised'} if key in ('fit-000','fit-010') else before
            self.assertEqual(doc.resolved()[key], expected)
        saved = deepcopy(doc.data)
        with self.assertRaises(ValueError): doc.edit(['fit-000','fit-010'], {'socket_fit':5})
        self.assertEqual(doc.data, saved)
        with self.assertRaises(ValueError): doc.edit(['missing'], {'roof':2})
        self.assertEqual(doc.data, saved)

    def test_save_as_rebases_profile_and_preserves_overrides(self):
        doc = Document(export.ROOT/'configs/ansi104.json')
        doc.change_profile(export.resolve_profile('osa-like'))
        doc.edit(['a'], {'legend':'B', 'socket_fit':.2})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'saved config.json'
            doc.save(path)
            self.assertFalse(doc.dirty)
            self.assertEqual(Document(path).resolved(), doc.resolved())
            self.assertEqual(Document(path).resolved()['space']['dish_depth'],0)
            doc.edit(['a'], {'legend':'C'})
            before = path.read_bytes()
            with patch.object(Path, 'replace', side_effect=OSError('locked')), self.assertRaises(OSError): doc.save(path)
            self.assertEqual(path.read_bytes(),before)
            self.assertTrue(doc.dirty)
            self.assertEqual(list(Path(folder).glob('*.tmp')),[])
        with self.assertRaisesRegex(ValueError,'separately'): doc.save(doc.profile_path)

    def test_snapshot_keeps_inputs_after_document_changes(self):
        doc = Document(export.ROOT/'configs/customization.json')
        before = doc.resolved()
        with tempfile.TemporaryDirectory() as folder:
            path = doc.snapshot(Path(folder)/'job')
            doc.edit(['raised'], {'legend':'B'})
            self.assertEqual(export.load_keys(path)[0],before)
            self.assertNotEqual(doc.resolved(),before)

    def test_profile_failure_does_not_change_document(self):
        doc = Document(export.ROOT/'configs/calibration.json')
        before = deepcopy(doc.data)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'invalid.json'
            path.write_text(json.dumps({'settings':{'roof':20}, 'rows':{'3':{}}}))
            with self.assertRaises(ValueError): doc.change_profile(path)
        self.assertEqual(doc.data,before)
        self.assertFalse(doc.dirty)

    def test_duplicate_remove_counts_and_safe_ids(self):
        doc = Document(export.ROOT/'configs/calibration.json')
        with self.assertRaises(ValueError): doc.duplicate('blank','../escape')
        doc.duplicate('blank','my-key')
        self.assertEqual(doc.resolved()['my-key'],doc.resolved()['blank'])
        self.assertEqual(doc.data['expected_count'],10)
        with self.assertRaises(ValueError): doc.duplicate('blank','my-key')
        doc.remove(['my-key'])
        self.assertEqual(doc.data['expected_count'],9)
        with self.assertRaises(ValueError): doc.remove(list(doc.resolved()))
        self.assertEqual(len(doc.resolved()),9)

    def test_numeric_fields_and_invalid_preview_diagnostics(self):
        self.assertEqual(parse_fields({'row':'3.0','socket_fit':'.15','legend':'A'}),{'row':3,'socket_fit':.15,'legend':'A'})
        with self.assertRaisesRegex(ValueError,'socket_fit'): parse_fields({'socket_fit':'bad'})
        with self.assertRaises(ValueError): export.validate(export.DEFAULTS | parse_fields({'wall':'nan'}))
        result = subprocess.CompletedProcess([],0,'','ERROR: assertion')
        with patch('ui_model.subprocess.run',return_value=result), self.assertRaisesRegex(ValueError,'assertion'):
            preview_job(export.DEFAULTS,'assembled',True,Path('missing.png'),'openscad')


@unittest.skipUnless(os.environ.get('KEYCAP_UI_TESTS') == '1', 'Set KEYCAP_UI_TESTS=1 for Tk tests')
class EditorTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        import ui
        self.root = tk.Tk(); self.root.withdraw()
        self.app = ui.App(self.root,export.ROOT/'configs/calibration.json')
        self.addCleanup(self.cleanup)
        self.errors = patch('ui.messagebox.showerror').start()
        self.addCleanup(patch.stopall)
        self.root.update()

    def cleanup(self):
        if self.root.winfo_exists():
            self.root.after_cancel(self.app.poll_id)
            self.root.destroy()

    def select(self, ids):
        self.app.tree.selection_set(ids)
        self.root.update()

    def test_selection_applies_edits_and_rejects_invalid_edit_without_losing_selection(self):
        self.select(['fit-000','fit-010'])
        self.assertEqual(self.app.variables['socket_fit'].get(),'<mixed>')
        self.app.variables['legend_mode'].set('raised')
        self.select(['blank'])
        keys = self.app.doc.resolved()
        self.assertEqual(keys['fit-000']['legend_mode'],'raised')
        self.assertEqual(keys['fit-010']['socket_fit'],.1)
        self.app.variables['wall'].set('bad')
        self.select(['fit-020'])
        self.assertEqual(self.app.selected,['blank'])
        self.assertEqual(list(self.app.tree.selection()),['blank'])
        self.assertEqual(self.app.variables['wall'].get(),'bad')
        self.errors.assert_called_once()

    def test_profile_change_preserves_key_overrides_and_editor_coverage(self):
        self.app.profile.set(str(export.resolve_profile('osa-like')))
        self.app.change_profile()
        self.assertEqual(set(self.app.variables),set(export.DEFAULTS))
        self.assertEqual(self.app.doc.resolved()['blank']['dish_shape'],'spherical')
        self.assertEqual(self.app.doc.resolved()['fit-020']['socket_fit'],.2)

    def test_background_error_restores_controls_and_protects_selection(self):
        def failure(emit):
            emit('Rendering test / assembled...')
            raise ValueError('test failure')
        self.app.start_job('Export',failure)
        self.select(['fit-020'])
        deadline = time.monotonic()+5
        while self.app.busy and time.monotonic()<deadline:
            self.root.update(); time.sleep(.01)
        self.assertFalse(self.app.busy)
        self.assertIn('test failure',self.app.status.get())
        self.assertEqual(self.app.selected,['blank'])
        self.assertIn('Rendering test',self.app.log.get('1.0','end'))
        self.errors.assert_called_once()

    @unittest.skipUnless(os.environ.get('KEYCAP_RENDER_TESTS') == '1', 'Set KEYCAP_RENDER_TESTS=1 for real UI jobs')
    def test_real_preview_and_export_through_ui(self):
        def wait_job():
            deadline = time.monotonic()+120
            while self.app.busy and time.monotonic()<deadline:
                self.root.update(); time.sleep(.02)
            self.assertFalse(self.app.busy)
            self.errors.assert_not_called()
        self.app.variables['legend_mode'].set('raised')
        self.app.variables['legend'].set('A')
        self.app.preview()
        wait_job()
        self.assertIsNotNone(self.app.image)
        self.assertIn(self.app.image.width(),(220,440))
        with tempfile.TemporaryDirectory() as folder:
            self.app.output.set(folder)
            self.app.export_selected(); wait_job()
            manifest = json.loads((Path(folder)/'manifest.json').read_text())
            self.assertEqual(list(manifest['keys']),['blank'])
            self.assertEqual(manifest['keys']['blank']['settings']['legend_mode'],'raised')
            self.assertTrue(manifest['keys']['blank']['mesh']['closed'])
            self.assertTrue((Path(folder)/'blank.3mf').is_file())
            self.assertEqual(manifest['keys']['blank']['units'], 'millimeter')
            # Protected-output errors must reach the GUI without replacing the STL.
            before = (Path(folder)/'blank.stl').read_bytes()
            self.app.export_selected()
            deadline = time.monotonic()+30
            while self.app.busy and time.monotonic()<deadline:
                self.root.update(); time.sleep(.02)
            self.assertFalse(self.app.busy)
            self.errors.assert_called_once()
            self.assertIn('Output exists',self.app.log.get('1.0','end'))
            self.assertEqual((Path(folder)/'blank.stl').read_bytes(),before)
