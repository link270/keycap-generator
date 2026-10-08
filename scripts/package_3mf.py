"""Millimeter geometry packages with named PrusaSlicer-compatible volumes.

No printer profile or G-code is embedded. Bambu Studio routes packages whose
Application metadata includes PrusaSlicer to its compatible volume-range reader.
Keep that explicit compatibility marker; the generator remains Keycap Generator.
See docs/multicolor.md for the format/source references and verification limits.
"""
import math
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT = "http://schemas.openxmlformats.org/package/2006/content-types"


def write_3mf(destination, parts, name):
    """Package ordered {part_name: binary_stl_path} without changing mesh coordinates."""
    if not parts:
        raise ValueError("3MF requires at least one part")
    model = ET.Element("model", {"unit": "millimeter", "xml:lang": "en-US", "xmlns": CORE, "xmlns:slic3rpe": "http://schemas.slic3r.org/3mf/2017/06"})
    ET.SubElement(model, "metadata", name="Application").text = "Keycap Generator (PrusaSlicer-compatible)"
    # Version 1 volume ranges; no source transforms or printer settings.
    ET.SubElement(model, "metadata", name="slic3rpe:Version3mf").text = "1"
    resources = ET.SubElement(model, "resources")
    obj = ET.SubElement(resources, "object", id="1", type="model", name=name)
    mesh = ET.SubElement(obj, "mesh")
    vertices = ET.SubElement(mesh, "vertices")
    triangles = ET.SubElement(mesh, "triangles")
    config = ET.Element("config")
    settings = ET.SubElement(config, "object", id="1", instances_count="1")
    ET.SubElement(settings, "metadata", type="object", key="name", value=name)
    vertex_count = triangle_count = 0
    low_xy = [math.inf, math.inf]
    for filament, (role, source) in enumerate(parts.items(), 1):
        data = Path(source).read_bytes()
        count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else 0
        if not count or len(data) != 84 + count * 50:
            raise ValueError(f"Invalid binary STL for 3MF: {source}")
        first = triangle_count
        # Share vertices within a volume, but keep touching material interfaces
        # topologically separate so each part remains a closed solid.
        indices = {}
        for offset in range(84, len(data), 50):
            values = struct.unpack_from("<12fH", data, offset)
            face = []
            for start in (3, 6, 9):
                point = values[start:start+3]
                if not all(math.isfinite(c) for c in point):
                    raise ValueError(f"Nonfinite STL coordinate: {source}")
                for axis in range(2):
                    low_xy[axis] = min(low_xy[axis], point[axis])
                if point not in indices:
                    indices[point] = vertex_count
                    vertex_count += 1
                    ET.SubElement(vertices, "vertex", dict(zip("xyz", map(repr, point))))
                face.append(indices[point])
            ET.SubElement(triangles, "triangle", dict(zip(("v1", "v2", "v3"), map(str, face))))
            triangle_count += 1
        volume = ET.SubElement(settings, "volume", firstid=str(first), lastid=str(triangle_count-1))
        for key, value in (("name", role), ("volume_type", "ModelPart"), ("extruder", str(filament))):
            ET.SubElement(volume, "metadata", type="volume", key=key, value=value)
    # 3MF import preserves placement instead of arranging STL objects. Keep the
    # entire key 10 mm inside positive bed XY, using one shared translation only.
    transform = f"1 0 0 0 1 0 0 0 1 {10-low_xy[0]} {10-low_xy[1]} 0"
    ET.SubElement(ET.SubElement(model, "build"), "item", objectid="1", transform=transform)
    types = ET.Element("Types", xmlns=CONTENT)
    for extension, content_type in (("rels", "application/vnd.openxmlformats-package.relationships+xml"),
                                    ("model", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"),
                                    ("config", "application/xml")):
        ET.SubElement(types, "Default", Extension=extension, ContentType=content_type)
    relationships = ET.Element("Relationships", xmlns=REL)
    ET.SubElement(relationships, "Relationship", Id="rel0", Target="/3D/3dmodel.model",
                  Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel")
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for filename, element in (("[Content_Types].xml", types), ("_rels/.rels", relationships),
                                  ("3D/3dmodel.model", model), ("Metadata/Slic3r_PE_model.config", config)):
            archive.writestr(filename, ET.tostring(element, encoding="utf-8", xml_declaration=True))
