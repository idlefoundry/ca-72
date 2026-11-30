"""Build the flat 1380 px design proof. Run from the repo with Python 3.11+ and Pillow."""
from base64 import b64encode
from collections import Counter
from functools import lru_cache
from html import escape
from pathlib import Path
import tomllib
from xml.etree import ElementTree

from PIL import ImageFont

DESIGN = Path(__file__).resolve().parent
SCALE = 1380 / 3108
HEIGHT, COMPACT = 788, 462
RAIL_TOP = 925 * SCALE
BAY_TOP = 1041 * SCALE
INK, DIM, COAL, CREAM = '#f1e5cb', '#b6c2c9', '#26282b', '#f1e5cb'
GLASS, AMBER, CYAN, OCHRE = '#141619', '#ffbb62', '#71c1c4', '#d3a979'
LINE, CAP = '#535855', '#35373a'
controls = tomllib.loads((DESIGN / 'controls.toml').read_text())['controls']
by_id = {control['id']: control for control in controls}
assert len(by_id) == len(controls)
font_path = DESIGN.parent / 'third_party/urw-gothic/URWGothic-Demi.otf'
metrics = []
output = []


@lru_cache
def font(size):
    return ImageFont.truetype(str(font_path), size * 8)


def add(markup):
    output.append(markup)


def rect(x, y, w, h, fill, stroke='none', radius=0, css=''):
    add(f'<rect class="{css}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'rx="{radius}" fill="{fill}" stroke="{stroke}"/>')


def path(d, color, width=1, extra=''):
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" {extra}/>')


def circle(x, y, r, fill, stroke='none'):
    add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}"/>')


def text(label, x, y, size=13, fill=INK, available=1380, available_h=30, display=False):
    left, top, right, bottom = [v / 8 for v in font(size).getbbox(label, anchor='ls')]
    # The display samples are positional stand-ins; the native display renderers own their glyphs.
    if display:
        font_class = ' class="display"'
    else:
        font_class = ''
        metrics.append((label, size, right-left, bottom-top, round(available, 1), round(available_h, 1)))
    assert right - left <= available and bottom - top <= available_h, (label, size, available, available_h)
    origin = x-(right+left)/2
    add(f'<text{font_class} x="{origin:.2f}" y="{y-(top+bottom)/2:.2f}" '
        f'font-size="{size}" fill="{fill}">{escape(label)}</text>')


def plate(x, y, w, h, label, width=None):
    rect(x, y, w, h, COAL, LINE, 3)
    if label:
        text(label, x+(width or w)/2, y+16, 14, DIM)


def start(title, note, height, y=0):
    add(f'<section id="{slug(title)}"><h2>{escape(title)}</h2><p>{escape(note)}</p>'
        f'<svg width="1380" height="{height}" viewBox="0 {y:.3f} 1380 {height}" '
        f'role="img" aria-label="{escape(title)}" xmlns="http://www.w3.org/2000/svg">')


def finish():
    add('</svg></section>')


def slug(title):
    return title.lower().replace(' · ', ' ').replace(' ', '-').replace('/', '-')


def bounds(item, variant=''):
    box = item.get(variant + '_hit', item['hit'])
    x, y = [v*SCALE for v in item.get(variant + '_pos', item['pos'])]
    left, top, right, bottom = [v*SCALE for v in box]
    return x, y, left, top, right-left, bottom-top


def key_cap(x, y, w, h, label, active=False, size=12):
    rect(x-w/2, y-h/2, w, h, '#62543e' if active else CAP, AMBER if active else LINE, 3)
    text(label, x, y, size, AMBER if active else INK, w-3, h-3)


def glass(x, y, w, h, label, size=13):
    rect(x-w/2, y-h/2, w, h, GLASS, LINE, 2)
    text(label, x, y, size, AMBER, w-5, h-1, display=True)


def dial(x, y, r, angle=-36):
    path(f'M {x-r-2} {y+8} A {r+4} {r+4} 0 1 1 {x+r+2} {y+8}', LINE)
    circle(x, y, r, GLASS, LINE)
    circle(x, y, r-4, CAP, '#626663')
    path(f'M {x} {y-r+7} v 6', CREAM, 2.5, f'transform="rotate({angle} {x} {y})"')


def detents(item, selected):
    ident = item['id']
    if ident.endswith('_range'):
        labels = ['LO', '32′', '16′', '8′', '4′', '2′']
    elif ident == 'filter_poles':
        labels = ['1', '2', '3', '4']
    elif ident == 'filter_mode':
        labels = ['LO', 'BP', 'HP', 'N']
    else:
        labels = ['△', '◢' if ident != 'osc3_waveform' else '◣', '↗', '⊓', '▔', '▏']
    for index, (label, box) in enumerate(zip(labels, item['detent_hits'], strict=True)):
        l, t, r, b = [value*SCALE for value in box]
        cx, cy = (l+r)/2, (t+b)/2
        if index == selected:
            rect(l+1, t+1, r-l-2, b-t-2, '#624b2e', radius=2)
        if ident.endswith('_waveform'):
            glyphs = ['M -4 3 L 0 -3 L 4 3', 'M -4 3 L 0 -3 V 2 L 4 -3',
                      'M -4 3 L 3 -3 V 3', 'M -4 3 V -3 H 3 V 3',
                      'M -4 3 V -3 H 4 V 3', 'M -4 3 H -1 V -3 H 1 V 3 H 4']
            glyph = ('M -3 -3 V 3 L 4 -3' if ident == 'osc3_waveform' and index == 1 else glyphs[index])
            path(glyph, INK, 1.3, f'transform="translate({cx:.2f} {cy:.2f})"')
        else:
            text(label, cx, cy, 10, INK, r-l-1, b-t-1)
        rect(l, t, r-l, b-t, 'none', CYAN, css='hit')


def fixture(item, label=None, variant='', shown=False, sample=None, caption_width=89):
    ident, kind = item['id'], item['kind']
    x, y, left, top, w, h = bounds(item, variant)
    caption = label or item.get('caption', item['label'])
    add(f'<g><title>{escape(ident)} · {escape(item["label"])}</title>')
    if kind in ('knob', 'selector'):
        r = min(w, h)/2 - 4
        selected = 2
        if ident in ('filter_mode', 'osc2_range', 'osc3_range'):
            selected = 0
        elif ident in ('filter_poles', 'osc1_range'):
            selected = 3
        angles = item.get('detent_angles')
        dial(x, y, r, angles[selected] if angles else -36)
        if item['surface'] == 'fx_pins':
            text(caption, x, y+r+7, 10, available=caption_width)
        elif item['surface'] != 'macro':
            text(caption, x, y-r-10, 12, available=caption_width)
        if kind == 'selector':
            detents(item, selected)
    elif kind == 'wheel':
        rect(x-19, y-h/2+4, 38, h-8, GLASS, LINE, 8)
        rect(x-13, y-36, 26, 72, CAP, LINE, 7)
        for dy in range(-28, 29, 7):
            path(f'M {x-10} {y+dy} h 20', '#717573')
        text(caption, x, y+h/2+7, 11, available=64)
    elif kind in ('key', 'white_key', 'black_key'):
        pressed = ident in ('key.8', 'key.16')
        if 'polygon' in item:
            points = ' '.join(f'{px*SCALE:.2f},{py*SCALE:.2f}' for px, py in item['polygon'])
            add(f'<polygon points="{points}" fill="{OCHRE if pressed else CREAM}"/>')
        else:
            rect(left, top, w, h, '#624b2e' if pressed else GLASS, '#70736b', 2)
        if ident in ('key.1', 'key.8', 'key.20', 'key.32', 'key.44'):
            text(caption, x, top+h-13, 12, COAL, w-4)
    elif kind == 'lamp':
        if ident == 'quality_indicator':
            glass(x, y, 44, 35, 'LO', 13)
            text('STATUS', x, y-27, 11, DIM, available=54)
        else:
            circle(x, y, min(w,h)/3, GLASS, LINE)
            circle(x, y, min(w,h)/5, AMBER if shown else '#634a34')
            if not ident.startswith('velocity_lamp.'):
                text(caption, x, y-min(w,h)/2-7, 11, available=72)
    elif kind == 'jack':
        r = min(w,h)/2-2
        ring = '#55575a' if ident == 'phones' else (OCHRE if ident == 'velocity_jack' else CYAN)
        circle(x, y, r, GLASS, ring)
        circle(x, y, r/2, COAL, LINE)
        if caption not in ('JACK', 'LEVEL'):
            text(caption, x, y+r+11, 11, DIM, available=65)
    elif kind == 'grip':
        for i in (5, 10, 15):
            path(f'M {left+w-i} {top+h-4} l {i-4} {-i+4}', DIM)
    elif kind in ('display', 'field'):
        glass(x, y, w-2, h-3, sample or caption, 9 if h<16 else (11 if h<22 else 13))
    elif kind in ('toggle', 'switch'):
        key_cap(x, y, min(w-4, 42), min(h-3, 19), '●' if shown else '—', shown, 10)
        if ident.endswith('_on') and ident != 'power':
            rect(x-11, y-3, 22, 6, GLASS, radius=1)
            circle(x+(6 if shown else -6), y, 2.5, AMBER if shown else DIM)
        if item['surface'] == 'wheels':
            text(caption, x-59, y-3, 10, available=86)
        else:
            text(caption, x, y-min(h/2, 23)-8, 11, available=caption_width)
    else:
        # The manifest's asymmetric key bounds include right-side note-value click space.
        w = min(w-3, 36) if ident.endswith(('_timed', '_shape_mod')) else w-2
        if item['surface'] == 'rail':
            w += 2
        if ident.endswith('_timed') and item['surface']=='lfo':
            w = 42
        size = 12
        if w < 48 or ident == 'arp.up_down':
            size = 11
        if w < 38 or item['surface'] == 'rail':
            size = 10
        key_cap(x, y, w, h-4, caption, shown, size)
    rect(left, top, *bounds(item, variant)[4:], 'none', CYAN, css='hit')
    add('</g>')


def track():
    rect(0, 0, 1380, RAIL_TOP, COAL, LINE, 5)
    rect(2, 3, 7, RAIL_TOP-6, GLASS)
    rect(1371, 3, 7, RAIL_TOP-6, GLASS)
    text('CA-72', 55, 24, 23, available=86)
    text('SUBWAY INTERLOCKING', 688, 24, 19)
    text('AUDIO MAIN LINE', 1210, 24, 14, DIM)
    path('M 1018 81 V 47 H 584 l -10 10 V 79', OCHRE, 1.7)
    path('M 570 73 l 4 5 4-5', OCHRE, 1.7)
    rect(680, 37, 202, 18, COAL)
    text('AMP → INPUT FEEDBACK', 781, 46, 11, OCHRE)
    for x in (409,648,924,1128):
        path(f'M {x} 89 V 402', LINE)
    path('M 29 81 H 1356', CREAM, 2.4)
    for x in (409,648,924,1128,1321):
        path(f'M {x-5} 77 l 5 4 -5 4', CREAM, 2.4)
    for x,label in [(212,'OSCILLATORS'), (528,'MIXER'), (785,'LADDER FILTER'),
                    (1023,'LOUDNESS AMP'), (1194,'MAIN OUTPUT'), (1329,'HOST OUT')]:
        circle(x, 81, 4.5, CREAM)
        text(label, x, 66, 14, available=138 if x<1270 else 88)
    path('M 1262 81 l 12 -29 h 82', CREAM, 1.45)
    text('FX → DEVICE OUT', 1316, 43, 10, available=107)
    text('STANDALONE', 1204, 51, 10, DIM)
    # Modulation/control markings sit in dedicated gutters.
    path('M 31 330 H 389 v -9', DIM, 1, 'stroke-dasharray="3 3"')
    text('PERFORMANCE', 211, 319, 11, DIM)
    path('M 653 319 H 915 M 914 319 V 278', DIM, 1, 'stroke-dasharray="3 3"')
    text('FILTER CONTOUR', 790, 311, 12, DIM)
    path('M 933 286 H 1118 M 1117 284 V 180', DIM, 1, 'stroke-dasharray="3 3"')
    text('LOUDNESS CONTOUR', 1023, 303, 12, DIM)
    text('CALIBRATION TONE INTO AMP', 1024, 324, 10, DIM)
    path('M 420 401 H 400 v -28 h 12', OCHRE, 1.7)
    path('M 408 369 l 4 4 -4 4', OCHRE, 1.7)
    text('HOST SIDECHAIN → PREAMP', 525, 401, 11, OCHRE)
    text('SYNTH OUTPUT', 1219, 195, 12, DIM)
    text('LOW · BAND · STEEP HIGH · NOTCH', 789, 392, 11, DIM)


def rail(active, standalone=False):
    rect(0, RAIL_TOP, 1380, BAY_TOP-RAIL_TOP, '#1c1f21', LINE, 3)
    path(f'M 16 {BAY_TOP-5} H 1364', LINE)
    for item in controls:
        ident = item['id']
        if item['surface'] != 'rail' or (ident == 'rail.fx' and not standalone):
            continue
        name = ident.split('.')[1]
        label = {'prev':'◀', 'next':'▶', 'star':'★', 'settings':'SET'}.get(name, item['label'])
        fixture(item, label, '' if standalone else 'plugin',
                shown=name in active, sample='FACTORY · INIT PATCH' if name=='name' else None)


def upper(standalone=False):
    track()
    for item in controls:
        if item['surface'] == 'upper':
            ident = item['id']
            fixture(item, shown=ident in ('power','power_lamp','osc1_on','main_output'),
                    caption_width=128 if ident=='osc3_control' else 89)
        elif item['surface'] == 'standalone' and standalone:
            fixture(item, sample='120 BPM' if item['id']=='standalone.tempo' else None,
                    shown=item['id']=='standalone.typing')
    # Identifiers carry the choices; the proof depicts a few explicitly.
    text('LO / HI / ULTRA', 1175, 388, 10, DIM, available=103)


display_samples = {
    'global.auto':'+0.0', 'global.voices':'4', 'global.width':'0.75', 'global.inner':'0.00',
    'global.detune':'12', 'global.drive':'+4.0', 'global.level':'−6.0', 'global.entropy':'0.20',
    'global.voice_field':'•       •       •       •', 'keyboard_range':'F2 — C6',
    'exp.input':'MPE INPUT', 'exp.last':'74 / C4', 'exp.modulates':'CUTOFF · MOD MIX',
    'exp.response':'VELOCITY RESPONSE', 'arp_rate.readout':'1/16', 'arp_octaves.readout':'2',
    'arp_gate.readout':'65', 'arp_swing.readout':'52',
}
short = {
    'pressure_mod':'PRESSURE MOD', 'pressure_filter':'PRESSURE CUTOFF',
    'timbre_mod':'TIMBRE MOD', 'timbre_filter':'TIMBRE CUTOFF', 'double':'DETUNE',
    'velocity_jack':'VELOCITY', 'note_priority':'NOTE PRIORITY', 'mod_wheel':'MOD', 'octave_down':'−', 'octave_up':'+',
    'global.auto_gain.on':'AUTO ON', 'arp.on':'ON', 'fx.lock':'LOCK',
}
for n in range(1, 5):
    for key, caption in [('mode','FREE / RETRIG / ENV'), ('phase','PHASE'), ('rate','RATE'),
                         ('waveform','WAVEFORM'), ('on','ON'), ('polarity','BI'),
                         ('fade','FADE'), ('level','LEVEL'), ('mono','MONO'), ('timed','TIMED')]:
        short[f'lfo{n}_{key}'] = caption
    display_samples[f'lfo{n}.scope'] = '∿     ∿     ∿'
    display_samples[f'lfo{n}.modulates'] = 'CUTOFF  +24%'
for n in range(1,7):
    display_samples[f'macro{n}.name'] = f'MACRO {n}'
for key in ('pressure_mod','pressure_filter','timbre_mod','timbre_filter','velocity_curve','velocity_floor'):
    display_samples[key+'.readout'] = '+0.0'


def bay(surface, hand='wheels'):
    rect(0, BAY_TOP, 1380, HEIGHT-BAY_TOP, '#1c1f21', LINE)
    plate(9, BAY_TOP+5, 151, HEIGHT-BAY_TOP-14, '')
    plate(169, BAY_TOP+5, 1200, HEIGHT-BAY_TOP-14, '')
    if surface in ('arp','fx'):
        # Drawer sits in front of the selected lower page.
        depth = SCALE*(265 if surface=='arp' else 370)
        for item in controls:
            if item['surface'] == 'global' and item['hit'][1]*SCALE > BAY_TOP+depth+14:
                fixture(item, short.get(item['id']), sample=display_samples.get(item['id']))
        plate(169, BAY_TOP+5, 1200, depth-5, '')
    if surface == 'global':
        for x,y,caption in [(280,479,'VOICE MODE'),(627,479,'STEREO MODE'),
                            (856,479,'PLACEMENT'),(1210,479,'OUTPUT')]:
            text(caption,x,y,12,DIM)
    for item in sorted(controls, key=lambda item: item['kind'] == 'black_key'):
        if item['surface'] not in (surface, hand, 'window'):
            continue
        ident = item['id']
        caption = short.get(ident)
        suffix = ident.split('.')[-1]
        if item['surface'] == 'fx' and suffix == 'name':
            display_samples[ident] = 'EMPTY SLOT' if 'slot1' not in ident else 'DELAY'
        if item['kind'] == 'display' and not ident.endswith('.readout') and ident not in display_samples:
            display_samples[ident] = item['label']
        fixture(item, caption,
                shown=ident in ('global.voice_mode.poly','global.stereo_mode.scatter',
                                'global.placement.even','global.auto_gain.on','arp.on','arp.up')
                or ident == 'fx.slot1.on'
                or (ident.startswith('velocity_lamp.') and int(suffix)<6),
                sample=display_samples.get(ident), caption_width=125 if surface in ('exp','lfo') else 89)
    if surface == 'keys':
        text('OCTAVE', 410, 477, 11, DIM)
    if surface == 'lfo':
        for n in range(1,5):
            (left, top, right, bottom), = by_id[f'lfo{n}_on']['alias_hits']
            x, y = (left+right)/2*SCALE, (top+bottom)/2*SCALE
            text(f'LFO {n}', x, y, 12, DIM, available=(right-left)*SCALE-7)
            rect(left*SCALE, top*SCALE, (right-left)*SCALE, (bottom-top)*SCALE, 'none', CYAN, css='hit')


def menu(x, y, w, title, entries, selected=0):
    h = 27 + 23*len(entries)
    rect(x,y,w,h,GLASS,LINE,3)
    rect(x+1,y+1,w-2,25,'#191d20',radius=3)
    text(title,x+w/2,y+13,12,DIM,w-16)
    for i, label in enumerate(entries):
        cy = y+27+23*(i+.5)
        if i==selected:
            rect(x+3,cy-10,w-6,20,'#5c492f',radius=2)
        text(label,x+w/2,cy,13,AMBER if i==selected else INK,w-14,19)


def preset_board(midi=False, edit=False):
    rect(11,463,1358,316,'#202326',LINE,4)
    for x, w, label in [(36,291,'SEARCH / TAGS'), (359,657,'MIDI LEARN' if midi else 'PRESET LIST'),
                        (1032,319,'PRESET')]:
        text(label,x+w/2,479,13,DIM)
        rect(x,491,w,275,GLASS,LINE,3)
    actions = ['Rename','Tags','Delete','Revert','Save as','Restore','MIDI Learn','Close']
    for index, label in enumerate(actions):
        key_cap(1072 + 78*(index%4), 521 + 34*(index//4), 72, 24, label, label=='MIDI Learn' and midi, 11)
    if midi:
        for j, (label, readout) in enumerate([('CUTOFF', 'CC 74'), ('EMPHASIS', 'LEARNING…'), ('GLIDE', 'UNASSIGNED')]):
            glass(521,530+j*31,298,24,label)
            glass(795,530+j*31,125,24,readout)
        for j, label in enumerate(['Learn','Cancel','Remove']):
            key_cap(420+j*76,654,69,23,label,label=='Learn',11)
        glass(642,704,540,26,'MOD WHEEL CC 1 RESERVED')
    else:
        glass(182,513,269,24,'SEARCH: BASS')
        for j, label in enumerate(['Bass','Lead','Keys','Poly','Arp','Init']):
            key_cap(103+133*(j%2),560+33*(j//2),110,25,label,j==0)
        for j, (label,w) in enumerate([('All',62),('Factory',82),('Mine',66),('Favourites',95)]):
            key_cap(404+91*j,512,w,23,label,j==0)
        for j, label in enumerate(['*   PLATFORM BASS   ·   FACTORY   ·   BASS',
                                    '     INIT PATCH       ·   FACTORY   ·   INIT',
                                    '     LATE TRAIN      ·   MINE      ·   POLY']):
            glass(689,551+j*30,628,26,label)
        glass(1191,622,294,30,'PLATFORM BASS · FACTORY')
        key_cap(1092,733,96,25,'Update')
        key_cap(1202,733,96,25,'Init')
    if edit:
        menu(442,582,494,'SAVE AS', ['Name     Platform Bass', 'Tags     Bass, Mono', 'Save', 'Cancel'],0)


start('Expanded · Global', '1380 × 788 editor baseline. Cream = fixed audio. Ochre = feedback or input. Dashed = control. Oscillators 2–3 are at LO for TIMED. All three waveforms are continuous for MOD.', HEIGHT)
upper()
rail({'global','panel'})
bay('global')
finish()

start('Compact plugin', '1380 × 462 compact baseline. PANEL reopens the lower bay. The grip remains reachable at the lower right.', COMPACT)
upper()
rail(set())
fixture(by_id['resize_grip'], variant='compact')
finish()

start('Compact standalone', 'Same 1380 × 462 editor crop. Tempo and standalone utilities stay visible. FX is available on the shorter-name standalone rail.', COMPACT)
upper(True)
rail(set(), True)
fixture(by_id['resize_grip'], variant='compact')
finish()

for title, active, hand, note in [
    ('Keys','keys','wheels','Forty-four live-source key shapes. Pressed C3 and G♯3 shown. Octave range remains above the keybed.'),
    ('LFO and macro','lfo','macro','LFO keeps four columns; MACRO replaces the left-hand wheel bank. Each collar is an assignment source.'),
    ('Arp drawer','arp','wheels','ARP opens over the lower page. Seven direction and latch controls plus four value wells.'),
    ('Expression','exp','wheels','EXP shows distinct input status, routing summary, pressure, timbre and velocity response.'),
    ('FX drawer and pins','fx','wheels','Standalone only. The active slot shows four pin rows with separate menu and value targets.'),
]:
    start(title, note, HEIGHT-round(RAIL_TOP), RAIL_TOP)
    selection = {active, 'panel'} | ({'macro'} if hand=='macro' else set())
    rail(selection, active=='fx')
    bay(active, hand)
    if active=='fx':
        for item in controls:
            if item['surface']!='fx_pins' or not item['id'].startswith('fx.slot1.'):
                continue
            tail = item['id'].split('.')[-1]
            sample = {'menu':'·','value':'0.50'}.get(tail)
            fixture(item, label={'menu':'⋯','value':'0.50'}.get(tail), sample=sample)
        menu(479,575,363,'EFFECT / PARAMETER BROWSER',
             ['Search effects','Maker · Type · Name · Recent','Delay   /   Replace','All parameters   /   Pinned',
              'Time · step · pin / unpin','Retry / Remove'],3)
    finish()

start('Presets and save', 'Sample scroll window with filter, rows, tags, preset actions and save overlay. Preset name remains the drawer trigger.', HEIGHT-round(RAIL_TOP), RAIL_TOP)
rail({'name','panel'})
preset_board(edit=True)
finish()

start('MIDI mapping list', 'MIDI learns from either the list or a control menu. Selected, learning, reserved and remove states are independent of the panel skin.', HEIGHT-round(RAIL_TOP), RAIL_TOP)
rail({'name','panel'}, True)
preset_board(midi=True)
finish()

start('Routing and entry overlays', 'Examples of live, anchored overlays. The cyan cable shows a macro-to-cutoff assignment, separate from the painted audio main line.', HEIGHT)
upper()
rail({'lfo','macro','panel'})
bay('lfo','macro')
x,y,*_ = bounds(by_id['macro1.jack'])
cut_x, cut_y, *_ = bounds(by_id['cutoff'])
path(f'M {x} {y} C 182 480, 648 459, {cut_x} {cut_y}', CYAN, 2.5,
     'stroke-dasharray="5 3"')
circle(cut_x,cut_y,28,'none',CYAN)
glass(749,170,82,24,'CC 74',11)
menu(790,153,218,'CUTOFF · MACRO 1',['Depth…      +24%', 'Remove', 'Enter value…', 'MIDI Learn'],0)
glass(757,268,154,28,'CUTOFF   2.50')
menu(305,530,232,'LFO 1',['Color · Amber', 'Edges · Soft', 'Reverse', 'Waveform · Stepped'],1)
menu(1015,533,234,'OSC 2 WAVEFORM',['Stepped','Continuous','Glide range…','MIDI bend range…'],1)
finish()

start('Compact settings', 'Settings fits the compact viewport. The submenu opens in the adjacent column. Menus anchor to the settings key and clamp within the editor.', COMPACT)
upper()
rail({'settings'})
fixture(by_id['resize_grip'], variant='compact')
menu(1061,66,281,'SETTINGS',['Realistic / Classic / Installed look','Lettering / Print','Dials / Window size',
     'What’s new','Hover cables','Wheel source','MPE options','Agents'],2)
menu(803,145,248,'WINDOW SIZE',['75%','100%','125%','150%','200%'],1)
finish()

start('Standalone audio and MIDI setup', 'Modal placement and representative choices. Apply, Cancel and status are always visible. Error and notice states use the same dark enamel and amber text.', HEIGHT)
upper(True)
rail({'settings','panel'},True)
bay('global')
rect(0,0,1380,HEIGHT,'#111317',css='veil')
rect(178,72,1024,649,COAL,LINE,6)
text('AUDIO & MIDI',690,104,23)
for i,(label,sample) in enumerate([
    ('Audio backend','Default'),('Output device','System output'),('Output channels','1 / 2'),
    ('External input','Off'),('Input channels','1 / 2'),('Sample rate','48000 Hz'),
    ('Buffer size','128 samples'),('MIDI input / channel','Auto / All'),('Tempo / source','120 BPM / Internal'),
]):
    cy=155+51*i
    text(label,423,cy,16,INK,223)
    glass(795,cy,420,34,sample,14)
key_cap(985,668,122,36,'Apply',True,14)
key_cap(835,668,122,36,'Cancel',False,14)
glass(455,668,405,38,'SETTINGS READY',13)
finish()

start('Notices and error states', 'Treatment samples for messages reached from settings, the release check or standalone setup.', 200)
for x, title, entries in [
    (21,'WHAT’S NEW', ['Release notes · scroll', 'Close']),
    (356,'UPDATE', ['A newer release is available', 'Check again']),
    (691,'REALTIME STATUS',['Audio is running dry', 'Open Audio & MIDI']),
    (1026,'STANDALONE ERROR',['Output device unavailable','Close']),
]:
    menu(x,28,313,title,entries,0)
finish()

header = '''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>CA-72 Subway Interlocking · 2D proof</title>
<style>
@font-face { font-family: "Panel"; src: url("data:font/otf;base64,PANEL_FONT") format("opentype"); font-weight: 600; }
body { background:#17191a; color:#f1e5cb; margin:24px; font:15px/1.5 system-ui,sans-serif; }
main,nav { max-width:1380px; }
section { overflow:auto; margin-top:36px; }
h1,h2 { margin:0; } p { margin:5px 0 13px; }
nav { display:flex; gap:8px 20px; flex-wrap:wrap; margin:12px 0 16px; }
a { color:#b8dadd; }
svg { display:block; font-family:"Panel","URW Gothic",sans-serif; font-weight:600; background:#202225; }
.display { opacity:.95; }
.hit { display:none; stroke-width:0.75; opacity:.78; }
#hits:checked ~ main .hit { display:inline; }
.veil { opacity:.78; }
</style>
<h1>CA-72 Subway Interlocking</h1>
<p>Flat placement proof at 1380 logical pixels. Hover controls for their manifest IDs. Glass contents are sample values.</p>
<nav>'''
titles = [piece.split('"><h2>')[0].removeprefix('<section id="') for piece in output if piece.startswith('<section')]
links = ''.join(f'<a href="#{title}">{title.replace("-", " ")}</a>' for title in titles)
header = header.replace('PANEL_FONT', b64encode(font_path.read_bytes()).decode('ascii'))
body = '\n'.join(output)
for svg in body.split('<svg ')[1:]:
    ElementTree.fromstring('<svg '+svg.split('</svg>')[0]+'</svg>')
(DESIGN/'proof.html').write_text(header+links+'</nav><input type="checkbox" id="hits"><label for="hits">Show target outlines</label><main>\n'+body+'\n</main>\n</html>\n')
stats = sorted(set(metrics), key=lambda entry: (entry[4]-entry[2], entry[0]))
print(f'{len(titles)} sheets; {len(metrics)} printed legend occurrences measured with bundled URW Gothic Demi')
for label,size,w,h,available,available_h in stats[:12]:
    print(f'{label:22s} {size:2d}px em, ink {w:5.1f} × {h:4.1f}px, allocated {available:5.1f} × {available_h:4.1f}px')
print('Legend em sizes:', dict(sorted(Counter(m[1] for m in metrics).items())))
