"""3MF millimeter, topology, alignment, and import metadata contracts."""
import math
import os
import subprocess
from pathlib import Path
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from test_geometry import export, triangles
from package_3mf import write_3mf, CORE, CONTENT, REL


class PackageTests(unittest.TestCase):
    def tetra(self, path, shift):
        a,b,c,d = [(x+shift[0], y+shift[1], z+shift[2]) for x,y,z in
                   ((0,0,0),(1,0,0),(0,1,0),(0,0,1))]
        faces = ((a,c,b),(a,b,d),(a,d,c),(b,c,d))
        data = b"\0"*80 + struct.pack("<I", len(faces))
        for face in faces:
            data += struct.pack("<12fH",0,0,0,*(v for point in face for v in point),0)
        path.write_bytes(data)

    def test_parts_keep_exact_coordinates_units_and_closed_indexed_topology(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            parts = {"body":folder/"body.stl", "legend":folder/"legend.stl"}
            self.tetra(parts["body"],(-9,-8,0))
            self.tetra(parts["legend"],(-1,-3,7))
            destination = folder/"key.3mf"
            write_3mf(destination,parts,'key & name')
            with ZipFile(destination) as archive:
                self.assertIsNone(archive.testzip())
                model = ET.fromstring(archive.read("3D/3dmodel.model"))
                config = ET.fromstring(archive.read("Metadata/Slic3r_PE_model.config"))
                types = ET.fromstring(archive.read("[Content_Types].xml"))
                rels = ET.fromstring(archive.read("_rels/.rels"))
                self.assertNotIn("Metadata/Slic3r_PE.config",archive.namelist())
            ns = {"m":CORE}
            self.assertEqual(model.get("unit"),"millimeter")
            self.assertEqual(len(model.findall("m:resources/m:object",ns)),1)
            self.assertEqual(len(model.findall("m:build/m:item",ns)),1)
            item = model.find("m:build/m:item",ns)
            self.assertEqual(item.get("objectid"),"1")
            self.assertEqual(list(map(float,item.get("transform").split())),[1,0,0,0,1,0,0,0,1,19,18,0])
            self.assertEqual(model.find("m:resources/m:object",ns).get("name"),'key & name')
            self.assertIn('PrusaSlicer',model.find("m:metadata",ns).text)
            self.assertEqual(rels.find(f"{{{REL}}}Relationship").get("Target"),"/3D/3dmodel.model")
            self.assertIn("model",{e.get("Extension") for e in types.findall(f"{{{CONTENT}}}Default")})
            vertices = [tuple(float(v.get(axis)) for axis in 'xyz') for v in model.findall('.//m:vertex',ns)]
            faces = [tuple(int(t.get(axis)) for axis in ('v1','v2','v3')) for t in model.findall('.//m:triangle',ns)]
            self.assertEqual(len(vertices),8)
            self.assertEqual(len(faces),8)
            for index, ((role, source), volume) in enumerate(zip(parts.items(),config.findall('.//volume')),1):
                metadata = {m.get('key'):m.get('value') for m in volume.findall('metadata')}
                self.assertEqual(metadata,{'name':role,'volume_type':'ModelPart','extruder':str(index)})
                selected=faces[int(volume.get('firstid')):int(volume.get('lastid'))+1]
                self.assertEqual([[vertices[i] for i in face] for face in selected],triangles(source))
                edges={}
                for a,b,c in selected:
                    for u,v in ((a,b),(b,c),(c,a)):
                        edge=tuple(sorted((u,v))); edges[edge]=edges.get(edge,0)+1
                self.assertTrue(all(count==2 for count in edges.values()))

    def test_single_and_split_packages_keep_independent_print_parts(self):
        self.assertEqual(export.export_packages('a',export.DEFAULTS),{'assembled':'a.3mf'})
        self.assertEqual(export.export_packages('a',export.DEFAULTS|{'legend_mode':'multicolor'}),{'assembled':'a.3mf'})
        self.assertEqual(export.export_packages('a',export.DEFAULTS|{'construction':'split'}),
                         {'shell':'a.shell.3mf','carrier':'a.carrier.3mf'})
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); source=folder/'single.stl'
            self.tetra(source,(0,0,0))
            write_3mf(folder/'single.3mf',{'shell':source},'shell')
            with ZipFile(folder/'single.3mf') as archive:
                config=ET.fromstring(archive.read('Metadata/Slic3r_PE_model.config'))
            self.assertEqual(len(config.findall('.//volume')),1)

    def test_invalid_or_empty_meshes_fail_packaging(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); source=folder/'bad.stl'; dest=folder/'bad.3mf'
            for data in (b'',b'not stl',b'\0'*84):
                source.write_bytes(data)
                with self.assertRaisesRegex(ValueError,'Invalid binary STL'):
                    write_3mf(dest,{'body':source},'bad')
            with self.assertRaises(ValueError):write_3mf(dest,{},'empty')
            self.tetra(source,(0,0,0))
            data=bytearray(source.read_bytes()); struct.pack_into('<f',data,96,math.nan); source.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'Nonfinite'):
                write_3mf(dest,{'body':source},'bad')


@unittest.skipUnless(os.environ.get("KEYCAP_SLICER_TESTS") == "1", "Set KEYCAP_SLICER_TESTS=1")
class SinglePackageSlicerTests(unittest.TestCase):
    def test_single_volume_remains_one_millimeter_after_import(self):
        executable = os.environ.get("PRUSASLICER", r"C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer-console.exe")
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); source=folder/'single.stl'
            PackageTests().tetra(source,(-1,-2,0))
            write_3mf(folder/'single.3mf',{'shell':source},'single')
            result=subprocess.run([executable,'--export-3mf','--output',str(folder/'imported.3mf'),str(folder/'single.3mf')],capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            with ZipFile(folder/'imported.3mf') as archive:
                model=ET.fromstring(archive.read('3D/3dmodel.model'))
                config=ET.fromstring(archive.read('Metadata/Slic3r_PE_model.config'))
            self.assertEqual(model.get('unit'),'millimeter')
            self.assertEqual(len(config.findall('object')),1)
            self.assertEqual(len(config.findall('.//volume')),1)
            vertices=model.findall(f'.//{{{CORE}}}vertex')
            for axis in 'xyz':
                positions=[float(v.get(axis)) for v in vertices]
                self.assertAlmostEqual(max(positions)-min(positions),1,places=5)
