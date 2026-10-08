"""PrusaSlicer import fixture; keeps STL vertices unchanged in one two-volume object.
AMF metadata is interpreted by PrusaSlicer's Format/AMF.cpp (version_2.9.3).
This is test infrastructure, not a printer-ready project exporter.
"""
import xml.etree.ElementTree as ET
from test_geometry import triangles


def write_amf(path, body, legend):
    amf = ET.Element('amf', unit='millimeter', version='1.1')
    obj = ET.SubElement(amf, 'object', id='0')
    ET.SubElement(obj, 'metadata', type='name').text = path.stem
    mesh = ET.SubElement(obj, 'mesh')
    vertices = ET.SubElement(mesh, 'vertices')
    # AMF uses indexed topology: share vertices instead of making each face an island.
    vertex_ids = {}
    for index, (name, stl) in enumerate((('body', body), ('legend', legend)), 1):
        volume = ET.SubElement(mesh, 'volume')
        ET.SubElement(volume, 'metadata', type='name').text = name
        ET.SubElement(volume, 'metadata', type='slic3r.extruder').text = str(index)
        for points in triangles(stl):
            face = ET.SubElement(volume, 'triangle')
            for offset, point in enumerate(points):
                if point not in vertex_ids:
                    vertex_ids[point] = len(vertex_ids)
                    coordinate = ET.SubElement(ET.SubElement(vertices, 'vertex'), 'coordinates')
                    for axis, value in zip('xyz', point):
                        ET.SubElement(coordinate, axis).text = repr(value)
                ET.SubElement(face, f'v{offset+1}').text = str(vertex_ids[point])
    ET.ElementTree(amf).write(path, encoding='utf-8', xml_declaration=True)
