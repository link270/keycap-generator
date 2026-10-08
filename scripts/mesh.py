"""Small, dependency-free checks for the binary STL files emitted by OpenSCAD."""
from collections import Counter
import math
from pathlib import Path
import struct


def inspect_stl(path: Path, *, require_connected=True, require_on_bed=True) -> dict:
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path.name}: missing or empty STL")
    count = struct.unpack_from("<I", data, 80)[0]
    if not count or len(data) != 84 + 50 * count:
        raise ValueError(f"{path.name}: invalid binary STL size")
    edges = Counter()
    directions = Counter()
    parents = {}
    volume = 0.0
    face_volumes = []
    low = [math.inf] * 3
    high = [-math.inf] * 3

    def root(v):
        parents.setdefault(v, v)
        while parents[v] != v:
            parents[v] = parents[parents[v]]
            v = parents[v]
        return v

    for i in range(count):
        values = struct.unpack_from("<12fH", data, 84 + 50 * i)
        vertices = [tuple(values[j:j + 3]) for j in (3, 6, 9)]
        if not all(math.isfinite(c) for v in vertices for c in v):
            raise ValueError(f"{path.name}: nonfinite coordinates")
        a, b, c = vertices
        ab = [b[j] - a[j] for j in range(3)]
        ac = [c[j] - a[j] for j in range(3)]
        normal = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        if sum(n*n for n in normal) < 1e-20:
            raise ValueError(f"{path.name}: degenerate triangle")
        face_volume = (a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2]) + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6
        volume += face_volume
        face_volumes.append((a, face_volume))
        for v in vertices:
            for axis in range(3):
                low[axis] = min(low[axis], v[axis])
                high[axis] = max(high[axis], v[axis])
        for u, v in ((a, b), (b, c), (c, a)):
            edge = tuple(sorted((u, v)))
            edges[edge] += 1
            directions[edge] += 1 if u < v else -1
            parents[root(u)] = root(v)
    if any(n != 2 for n in edges.values()) or any(directions.values()):
        raise ValueError(f"{path.name}: mesh is not closed with consistent winding")
    components = len({root(v) for v in parents})
    component_volumes = Counter()
    for vertex, signed_volume in face_volumes:
        component_volumes[root(vertex)] += signed_volume
    if (require_connected and components != 1) or any(v <= 0 for v in component_volumes.values()):
        raise ValueError(f"{path.name}: invalid connectedness or nonpositive component volume")
    if low[2] < -0.002 or (require_on_bed and abs(low[2]) > 0.002):
        raise ValueError(f"{path.name}: model is not on the bed (min Z={low[2]:.5f})")
    return {"triangles": count, "bounds_mm": [low, high], "volume_mm3": round(volume, 4),
            "closed": True, "consistent_winding": True, "components": components}
