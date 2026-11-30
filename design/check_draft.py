"""Check source declarations and fixed drawing geometry without compiling CA-72."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import re
import tomllib

DESIGN = Path(__file__).resolve().parent
PLUGIN = DESIGN.parent / 'crates/ca72-plugin/src'
manifest = tomllib.loads((DESIGN/'controls.toml').read_text())
controls = manifest['controls']


def duplicates(items):
    return [name for name, count in Counter(items).items() if count > 1]


def struct(source, name):
    return source.split(f'pub struct {name} {{', 1)[1].split('\n}', 1)[0]


def declared_ids(source):
    return re.findall(r'#\[id = "([^"]+)"\]', source)


params = struct((PLUGIN/'params.rs').read_text(), 'Ca72Params')
lfo = (PLUGIN/'lfo.rs').read_text()
nested = re.findall(r'#\[nested\(id_prefix = "([^"]+)"[^\n]+\n\s+pub \w+: crate::lfo::(\w+)', params)
assert len(nested) == params.count('#[nested('), 'unparsed nested parameter declarations'
declared = declared_ids(params)
for prefix, name in nested:
    declared.extend(f'{prefix}_{id_}' for id_ in declared_ids(struct(lfo, name)))
mapped = [param for control in controls for param in control['param']]
excluded = set(manifest['excluded'])
for keys in (declared, mapped, [c['id'] for c in controls], [c['element'] for c in controls]):
    assert not duplicates(keys), duplicates(keys)
assert all(manifest['excluded'].values())
assert not excluded.intersection(mapped)
missing = set(declared) - set(mapped) - excluded
extra = (set(mapped) | excluded) - set(declared)
assert not (missing or extra), (sorted(missing), sorted(extra))

for c in controls:
    x, y = c['pos']
    left, top, right, bottom = c['hit']
    assert 0 <= left < right <= 3108 and 0 <= top < bottom <= 1775, c['id']
    assert left <= x <= right and top <= y <= bottom, c['id']
    assert c['states'] and not duplicates(c['states']) and c['element'], c['id']
    for px, py in c.get('polygon', []):
        assert left <= px <= right and top <= py <= bottom, c['id']
    detents = c.get('detent_hits', [])
    assert len(detents) == len(c.get('detent_angles', [])), c['id']


def check_rectangles(rectangles, height):
    for name, (l, t, r, b) in rectangles:
        assert 0 <= l < r <= 3108 and 0 <= t < b <= height, name
    for (name, a), (other, b) in combinations(rectangles, 2):
        crosses = all(min(a[k+2], b[k+2]) > max(a[k], b[k]) + .001 for k in (0, 1))
        assert not crosses, (name, other)


# Menus use viewport-relative anchor rules. Key bounding boxes enclose notched polygons.
# Check rectangular proxies for fixed controls, apart from the keybed and dynamic overlays.
layouts = [('upper',), ('upper', 'standalone'), ('wheels', 'global'),
           ('wheels', 'exp'), ('wheels', 'arp'), ('macro', 'lfo'), ('wheels', 'fx', 'fx_pins')]
for surfaces in layouts:
    rectangles = []
    for c in controls:
        if c['surface'] in surfaces:
            rectangles.append((c['id'], c['hit']))
            rectangles.extend((f"{c['id']} legend {i}", h) for i, h in enumerate(c.get('detent_hits', [])))
    check_rectangles(rectangles, 925 if 'upper' in surfaces else 1775)

for field in ['plugin_hit', 'hit']:
    rectangles = [(c['id'], c[field]) for c in controls if c['surface'] == 'rail' and field in c]
    compact_grip = next(c['compact_hit'] for c in controls if c['id'] == 'resize_grip')
    check_rectangles(rectangles + [('compact grip', compact_grip)], 1041)

print(f'{len(controls)} entries, {len(mapped)} mapped parameter declarations, '
      f'{len(excluded)} exclusions, {sum(not c["param"] for c in controls)} entries with no parameter ownership')
print('0 missing or extra declared parameters, duplicate IDs, duplicate element names or fixed proxy overlaps')
for surface, count in sorted(Counter(c['surface'] for c in controls).items()):
    print(f'{surface:22} {count:3}')
