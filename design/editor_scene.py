"""Visual context and repeated data for the Stage 1 drawer witnesses."""

from artwork import DRAWERS, Legend, moved, page_controls, rail_controls, star_points
from drawers import PRESETS


def build(page, box, text, line, control, materials, plate):
    iron, soot, brass, ivory = materials

    def label(x,y,value,size=34,mat=ivory,width=None,z=1.7):
        text(Legend(x,y,value,size),z,mat,width=width)

    def card(x,y,w,h):
        box("Rebate in continuous iron",x,y,.6,w,h,1.2,iron,14)
        for side in (-1,1):
            yy=y+side*h/2
            line("Brass drawer rail",[(x-w/2,yy),(x+w/2,yy)],2,1.6,brass)
            xx=x+side*w/2
            line("Brass drawer stile",[(xx,y-h/2),(xx,y+h/2)],2,1.6,brass)

    def guest(c,id_=None):
        element = "context."+ (id_ or c["id"])
        control({**c,"element":element},plate)

    def line_row(x,y,w,name,meta=""):
        line("Engraved row divider",[(x-w/2,y+27),(x+w/2,y+27)],1.6,.7,brass)
        label(x-240,y,name,32,width=w*.52)
        if meta:
            label(x+275,y,meta,26,width=w*.40)

    if page in DRAWERS:
        # The live preset rail is the top edge of the visible lower bay.
        for c in rail_controls(222):
            guest(c)

    if page in {"presets","preset_list"}:
        card(1719,727,2600,851)
        if page=="preset_list":
            for c in page_controls("presets"):
                if c["id"] != "presets.update":
                    guest(c)
        label(620,490,"FAVORITE",24)
        label(1060,490,"PRESET",25)
        label(1930,490,"COLLECTION / TAG",25)
        label(2560,290,"PRESET ACTIONS",29)
        for i,(name,tags,star) in enumerate(PRESETS):
            y=532+i*73
            if i==0 and page=="preset_list":
                continue
            box("Selected preset" if i==0 else "Recessed record",1376,y,.9,1720,61,1.8,
                soot if i==0 else iron,3)
            line("Row rule",[(516,y+30),(2236,y+30)],1.9,.9,brass)
            line("Favorite star",star_points(605,y,15),3,2.4 if star else 1.05,brass)
            label(1060,y,name,35,z=3)
            label(1930,y,tags,29,z=3)
        if page=="presets":
            label(1420,1130,"8 PRESETS",27)
        else:
            label(600,446,"FILTER",22)
    elif page=="settings":
        card(1719,733,2565,842)
        label(1090,293,"APPEARANCE AND CONTROL",32)
        label(2520,288,"EDITOR AND STANDALONE",31)
        for i,name in enumerate(("Look","Lettering","Panel print","Dial scale","Agent access")):
            label(746,384+i*120,name,33)
    elif page=="settings_submenu":
        card(1100,697,1140,812)
        card(2270,697,1120,812)
        label(1100,308,"WINDOW / EXPRESSION",32)
        label(2270,308,"MIDI LEARN",32)
    elif page=="preset_edit":
        card(1719,732,1320,728)
        label(1719,366,"SAVE AS PRESET",38)
        for i,(name,tag,_) in enumerate(PRESETS[:5]):
            label(585,450+i*106,name,30,width=380)
            label(2765,450+i*106,tag,24,width=365)
    elif page=="midi_list":
        card(1685,716,2520,835)
        label(1070,387,"CONTROL",31)
        label(1980,387,"BINDING",31)
        for i,(name,code) in enumerate((("Emphasis","CC 71"),("Mod Mix","Unassigned"),
                                          ("Main Volume","CC 07"))):
            line_row(1535,575+i*75,1715,name,code)
    elif page=="standalone_menu":
        card(1580,687,1410,774)
        label(1580,349,"OUTPUT DEVICE",38)
        for i,name in enumerate(("External USB Audio","Studio Interface","HDMI Output","System Default")):
            line_row(1580,543+i*82,1050,name)
    elif page=="standalone_status":
        card(1719,653,1990,735)
        label(1719,303,"AUDIO AND MIDI STATUS",37)
    elif page=="notices":
        card(1340,708,1580,804)
        card(2600,701,840,790)
        for i,body in enumerate((
            "Preset names now accept host keyboard input.",
            "Open MIDI Learn to review the current mappings.",
            "Standalone effects can be pinned to a slot.",
            "Changes require an audio device restart.",
            "See the installed version for full release notes.",
        )):
            label(1320,502+i*64,body,30,width=1270)
    elif page=="fx_browser":
        card(1665,729,2630,857)
        label(1080,290,"CHOOSE EFFECT",30)
        label(2420,292,"SLOT 2 PARAMETERS",31)
        for i,(name,kind) in enumerate((("Spring Tank","Reverb"),("Tape Colour","Saturation"),
                                        ("Valve Filter","Filter"),("Workshop Chorus","Modulation"))):
            line_row(1080,618+i*76,1100,name,kind)
    elif page=="parameter_menu":
        for i,x in enumerate((994,2280)):
            card(x,560,1100,415)
            label(x,369,"PERFORMANCE" if i==0 else "OSCILLATOR SHAPE",29)
            knob = next(c for c in page_controls("main") if c["id"]==("glide" if i==0 else "osc2_waveform"))
            guest(moved(knob,(x,885)))
            line("Popover pointer",[(x,766),(x,802)],2,2,brass)
            label(x,999,"GLIDE" if i==0 else "WAVE SHAPE",30)
    elif page=="lfo_menu":
        for i in range(1,5):
            x=580+(i-1)*760
            card(x,516,600,352)
            label(x,365,f"LFO {i} WAVEFORM",27)
            knob = next(c for c in page_controls("lfo") if c["id"]==f"lfo{i}_waveform")
            guest(moved(knob,(x,806)))
            line("Popover pointer",[(x,692),(x,722)],2,2,brass)
    elif page=="modulation_overlay":
        card(1719,715,2680,823)
        line("Route card partition",[(2140,341),(2140,1080)],1.8,1.25,brass)
        label(638,328,"LFO 1 SEND",30)
        label(1610,328,"FILTER CUTOFF",30)
        label(2440,319,"ROUTE AND VALUE",28)
        line("Depth tap lead",[(1118,571),(1125,604),(1125,697)],6,2.6,brass)
    elif page=="fx":
        for i in range(4):
            x=555+i*775
            card(x,630,652,630)
            label(x,356,f"SLOT {i+1}",37)
            if i<3:
                line("Post-synth audio coupling",[(x+330,618),(x+445,618)],17,13,brass)
    elif page=="wheels":
        for i,word in enumerate(("LOW","LAST","HIGH")):
            label(1640+70*i,345,word,22)
        for x in (1360,1960,2480):
            line("Scribed performance division",[(x,310),(x,835)],.65,1,brass)
