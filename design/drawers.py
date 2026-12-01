"""Representative open drawers and contextual popovers in panel coordinates.

Each witness binds a stock target ID to a specific visible affordance. Extra list
instances are view data and have no additional bindings.
"""
PRESETS = (
    ("Warm Start", "Factory / Bass", True),
    ("Air Column", "Factory / Lead", False),
    ("Boiler Room", "Mine / Bass", True),
    ("Low Pressure", "Factory / Drone", False),
    ("Night Shift", "Mine / Lead", False),
    ("Pilot Light", "Factory / Keys", True),
    ("Return Valve", "Factory / Bass", False),
    ("Workshop Keys", "Mine / Keys", False),
)

# id suffix, label or data value, visual role, centre, size
def item(id_, label, kind, x, y, w, h):
    return id_, label, kind, (x,y), (w,h)


def column(x, y, rows, width=660, pitch=81):
    return [item(id_, label, kind, x,y+i*pitch,width,61)
            for i,(id_,label,kind) in enumerate(rows)]


def settings_rows():
    rows = []
    for i, (left,right) in enumerate((
        (("look_realistic","Realistic"),("look_classic","Classic")),
        (("lettering_standard","Standard"),("lettering_large","Large")),
        (("print_standard","Standard"),("print_quiet","Quiet")),
        (("dials_hardware","Hardware"),("dials_semitones","Semitones")),
        (("agents_allow","Allow"),("agents_off","Off")),
    )):
        y = 384 + i*120
        rows.extend((item(*left,"radio_on",1250,y,465,66),
                     item(*right,"radio_off",1740,y,465,66)))
    return rows + column(2530,346,(
        ("installed_look","Installed looks    ›","menu"),
        ("window_size","Window size    ›","menu"),
        ("hover_cables","Hover cables","radio_on"),
        ("wheel_source","Mod wheel source    ›","menu"),
        ("mpe_options","MPE options    ›","menu"),
        ("audio_midi","Audio & MIDI    ›","menu"),
        ("agent_setup","Agent setup    ›","menu"),
        ("agent_status","Agent access enabled","status"),
        ("whats_new","What’s New    ›","menu"),
    ))


def preset_actions():
    rows = [item("search","Find presets…","search",1100,345,1260,62)]
    rows += [item(id_,label,"radio_on" if i==0 else "radio_off",600+335*i,447,290,59)
             for i,(id_,label) in enumerate((("all","All"),("factory","Factory"),
                                           ("mine","Mine"),("favourites","Favorites")))]
    rows += column(2560,351,(
        ("save_as","Save As…","button"),("rename","Rename…","button"),
        ("tags","Edit Tags…","button"),("delete","Delete…","button"),
        ("init","Initialize","button"),("restore","Restore Factory","button"),
        ("revert","Revert Changes","button"),("midi_learn","MIDI Learn…","button"),
        ("update","Check for Update","button"),("close","Close","button"),
    ),550,73)
    return rows


def records(page):
    if page == "settings":
        return settings_rows()
    if page == "presets":
        return preset_actions()
    if page == "preset_list":
        return [
            item("tag_chip","Factory   ×","chip",1890,345,238,56),
            item("row","","selected_row",1435,532,1830,54),
            item("star","★","star",605,532,68,54),
            item("preset_name",PRESETS[0][0],"readtext",1060,532,690,54),
            item("preset_tags",PRESETS[0][1],"readtext",1930,532,640,54),
            item("update_status","Up to date","status",2560,935,550,60),
        ]
    if page == "preset_edit":
        return column(1719,430,(
            ("save_name","Name","section"),("edit_field","Boiler Room II  |","field"),
            ("save_tags","Mine   ×       Bass   ×","chip"),
            ("delete_message","Replace existing preset?","status"),
            ("status","Existing tags will be kept.","readtext"),
        ),1080,100) + [item("cancel","Cancel","button",1440,985,285,74),
                       item("confirm","Save","selected_button",2000,985,285,74)]
    if page == "lfo_menu":
        return [
            item(f"lfo{i}.{suffix}", label, kind, 580+(i-1)*760, y, 545,72)
            for i in range(1,5) for suffix,label,kind,y in (
                ("wave_mode","Waveform     Continuous" if i==1 else "Waveform     Stepped","menu",486),
                ("reverse","Reverse", "radio_on" if i==2 else "radio_off",577))]
    if page == "parameter_menu":
        return (
            column(994,450,(("glide_range","Glide range    Long","radio_on"),
                             ("midi_bend_range","Bend range    ±2 semitones","menu")),900,100)
            + [item(f"osc{i}_shape_mode",f"Osc {i}     "+("Continuous" if i==2 else "Stepped"),
                    "menu",2280,450+(i-1)*100,940,71) for i in range(1,4)]
        )
    if page == "settings_submenu":
        return column(1100,386,(
            ("window_size_choice","100%    Default","radio_on"),
            ("wheel_source_choice","MIDI controller    ›","menu"),
            ("wheel_cc_choice","CC 01    Modulation Wheel","radio_on"),
            ("mpe_input","Lower zone","radio_on"),("timbre_rest","Timbre rest    64","menu"),
            ("quality_shutter","Show quality shutter","radio_on"),
        ),950,104) + column(2270,386,(
            ("midi_learn","Learn controller…","menu"),("midi_cancel","Cancel learning","menu"),
            ("midi_remove","Clear binding","menu"),("midi_list","Open MIDI map…","menu"),
        ),950,104)
    if page == "midi_list":
        return [
            item("row","Filter Cutoff","selected_row",1180,474,1180,68),
            item("controller_value","CC 74","chip",1980,474,265,62),
            item("reserved","CC 01 · reserved for Mod Wheel","readtext",1390,820,1250,58),
            item("status","Move a MIDI control…","status",1390,1000,1250,66),
        ] + column(2660,474,(
            ("learn","Learn","selected_button"),("remove","Remove","button"),
            ("cancel","Cancel","button"),
        ),470,112)
    if page == "standalone_menu":
        return [
            item("choice","✓   Built-in Output","selected_row",1580,451,1030,64),
            item("scroll","","scroll",2210,634,26,405),
            item("previous_page","‹   Previous","button",1320,945,375,68),
            item("next_page","Next   ›","selected_button",1870,945,375,68),
        ]
    if page == "standalone_status":
        return column(1719,395,(
            ("audio_backend","Audio backend   ALSA","readtext"),
            ("status","Built-in Output · 48 kHz · 128 samples","status"),
            ("error","Audio device could not be opened.","notice_line"),
            ("realtime_warning","Realtime priority unavailable. Audio continues at normal priority.","notice_line"),
        ),1700,139)
    if page == "notices":
        return [
            item("release_notes","Version 0.3  ·  Release notes","section",1320,389,1380,60),
            item("release_notes_scroll","","scroll",2060,606,28,340),
            item("release_notes_close","Close","button",1880,882,275,60),
            item("update","Check for update","button",880,882,420,60),
            item("realtime","Realtime priority unavailable","notice_line",2600,391,710,62),
            item("settings_status","Changes applied","status",2600,500,710,58),
            item("standalone_error","Could not open audio device","notice_line",2600,626,710,60),
            item("standalone_error_close","Dismiss","button",2600,727,280,58),
            item("ultra_notice_dismiss","ULTRA uses additional CPU   ·   Dismiss","button",2600,880,710,65),
        ]
    if page == "fx_browser":
        return [
            item("search","Find effects…","search",1080,352,1100,62),
            item("effect_row","Room Echo                  Delay","selected_row",1080,527,1100,64),
            item("all_parameters","Parameters","radio_on",2210,414,400,62),
            item("pinned_parameters","Pinned","radio_off",2660,414,400,62),
            item("parameter_row","Feedback","selected_row",2150,532,480,60),
            item("value","35 %","field",2525,532,200,60),
            item("step","›","button",2740,532,90,60),
            item("status","Room Echo selected","status",1080,956,1100,60),
            item("confirmation","Replace slot 2 with Room Echo?","status",2440,830,940,62),
        ] + [
            item(f"fx.order.{key}",label,"radio_on" if i==0 else "radio_off",630+i*300,440,267,58)
            for i,(key,label) in enumerate((("name","Name"),("maker","Maker"),
                                           ("type","Type"),("recent","Recent")))
        ] + [
            item(id_,label,"button",2080+i%3*360,637+i//3*90,302,62)
            for i,(id_,label) in enumerate((("pin","Pin"),("repin","Re-pin"),("unpin","Unpin"),
                                           ("replace","Replace"),("remove","Remove"),("retry","Retry")))]
    if page == "modulation_overlay":
        return [
            item("source","LFO 1","jack",638,442,70,70),
            item("target","Filter Cutoff","knob",1610,442,124,124),
            item("assignment_ring","","ring",1610,442,185,185),
            item("routing_cable","","cable",1118,571,290,82),
            item("depth","Depth","knob",1125,770,124,124),
            item("midi_map_mark","CC 74","chip",1610,584,180,60),
            item("tooltip","Cutoff frequency  ·  0.6","tooltip",1160,973,670,90),
            item("value_entry","0.60  |","field",2460,704,550,65),
            item("entry_status","Enter to apply","status",2460,789,550,57),
        ] + column(2480,365,(
            ("assign","Add routing…","selected_button"),("remove","Remove route","menu"),
            ("remove_all","Clear all routes","menu"),
        ),650,95) + column(2480,893,(
            ("lfo_colour","LFO colour   Amber","menu"),("lfo_edges","Edges   Smooth","menu"),
        ),630,80) + column(1900,902,(
            ("macro_colour","Macro colour   Sage","menu"),("macro_rename","Rename macro…","menu"),
        ),430,80)
    raise KeyError(page)
