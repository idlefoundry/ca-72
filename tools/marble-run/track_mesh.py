"""Build the continuous closed U-channel mesh, including the three-lane junction."""
from collections import Counter
import json
from pathlib import Path
import sys

from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.geometry import LineString
from shapely.ops import unary_union

from layout import OUT, SPEC, polyline

paths = [LineString(polyline(path)) for path in [*SPEC["lanes"], SPEC["trunk"]]]
profile = [(14, 0), (14, 6), (12.4, 8.5), (9.3, 8.5), (5.6, 3.7)]
contours = [unary_union([path.buffer(r, quad_segs=12) for path in paths]) for r, _ in profile]
assert all(c.geom_type == "Polygon" and not c.interiors for c in contours)
vertices, faces, indices, materials = [], [], {}, []


def vertex(xy, z):
    key = (*map(lambda v: round(v, 8), xy), z)
    if key not in indices:
        indices[key] = len(vertices)
        vertices.append(key)
    return indices[key]


def face(points, material):
    faces.append([vertex(xy, z) for xy, z in points])
    materials.append(material)


# The outer vertical wall uses identical outlines, followed by triangulated annular slopes.
outer = list(orient_polygons(contours[0]).exterior.coords)
for a, b in zip(outer, outer[1:]):
    face([(b, 0), (a, 0), (a, 6), (b, 6)], 0)
for triangles, z, material, reverse in [
    (constrained_delaunay_triangles(contours[0]), 0, 0, True),
    (constrained_delaunay_triangles(contours[-1]), profile[-1][1], 2, False),
]:
    for triangle in orient_polygons(triangles).geoms:
        ring = list(triangle.exterior.coords)[:-1]
        face([(xy, z) for xy in (ring[::-1] if reverse else ring)], material)
for i in range(1, len(profile)-1):
    a, b = contours[i], contours[i+1]
    inner = set(b.exterior.coords)
    triangles = constrained_delaunay_triangles(a.difference(b))
    for triangle in orient_polygons(triangles).geoms:
        ring = list(triangle.exterior.coords)[:-1]
        face([(xy, profile[i+1][1] if xy in inner else profile[i][1]) for xy in ring],
             [0, 1, 0, 2][i])

edges = Counter(tuple(sorted((a, b))) for polygon in faces
                for a, b in zip(polygon, polygon[1:]+polygon[:1]))
assert all(count == 2 for count in edges.values()), "Track mesh must be closed"

# The milling tool follows the same paths with a fine reveal around the insert.
pocket = orient_polygons(unary_union([path.buffer(14.7, quad_segs=12) for path in paths]))
vertices_cut = []
faces_cut = []
cut_indices = {}


def cut_vertex(xy, z):
    key = (*xy, z)
    if key not in cut_indices:
        cut_indices[key] = len(vertices_cut)
        vertices_cut.append(key)
    return cut_indices[key]


outline = list(pocket.exterior.coords)
for a, b in zip(outline, outline[1:]):
    faces_cut.append([cut_vertex(xy, z) for xy, z in [(b, -9), (a, -9), (a, 3), (b, 3)]])
for triangle in orient_polygons(constrained_delaunay_triangles(pocket)).geoms:
    ring = list(triangle.exterior.coords)[:-1]
    faces_cut.append([cut_vertex(xy, 3) for xy in ring])
    faces_cut.append([cut_vertex(xy, -9) for xy in reversed(ring)])

output = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
output.mkdir(parents=True, exist_ok=True)
(output / "track-mesh.json").write_text(json.dumps(dict(
    vertices=vertices, faces=faces, materials=materials,
    pocket=dict(vertices=vertices_cut, faces=faces_cut)
)))
