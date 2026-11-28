# Drum view: a Drum Rack track, the 16x3 matrix, focus row, pad window, layers, Drum switch.
exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
import types as _t
trk0=SONG.visible_tracks[0]
class Pad(object):
    def __init__(s, note, name, filled): s.note=note; s.name=name; s.chains=[object()] if filled else []; s.mute=False; s.solo=False
names={36:"Kick 808",38:"Snare",42:"Closed Hat",46:"Open Hat",49:"Crash"}
rack=_t.SimpleNamespace(name="Kit", can_have_drum_pads=True, drum_pads=[Pad(n, names.get(n,""), n in names) for n in range(128)], parameters=[])
trk0.__dict__['devices']=[rack]
clip.canonical_parent=_t.SimpleNamespace(canonical_parent=trk0)
clip.notes=[[36,t*0.25,0.25,110,False] for t in (0,4,8,12)]+[[38,t*0.25,0.25,90,False] for t in (4,12)]+[[42,t*0.25,0.1,70,False] for t in range(0,16,2)]
clip.name="Beat"; SH.step_clip_seen=None; tick(4); Clock.t+=3; tick(2)
L=u0._led_state
def matrix():
    rows=[]
    for port in (1,3,2):
        rows.append("".join(("#" if (L.get((s,port)) if port!=2 else not L.get((s,port))) else ".") for s in range(8)))
    return " / ".join(rows)
def hits(p): return sorted(round(n[1]/0.25) for n in clip.notes if n[0]==p)
t,b,s=screen(); print("drum view:", u0._drum_on(), "| layer", SH.step_layer, "| 2x40 |%s|\n   |%s|" % (t,b))
print("matrix steps 1-8 (Kick / Snare / Closed Hat):", matrix(), "| SA", u0._name_cache.get(8))
print("scribbles (focus row Kick, Len layer):", [u0._name_cache.get(i) for i in range(8)])
press(1,1); print("[SEL] 2 -> kick", hits(36), "| focus", SH.drum_focus)
press(1,1); print("[SEL] 2 again -> kick", hits(36))
press(2,3); print("[SOLO] 3 -> snare", hits(38), "| focus", SH.drum_focus, "| SA", u0._name_cache.get(8))
key(0x08,4,True); press(0,2); key(0x08,4,False); print("ALT + [ON] 1 -> focus", SH.drum_focus, "| hats", hits(42))
Clock.t+=1.5; tick(2); u0.receive_midi((0xB0,0x00,0x40)); u0.receive_midi((0xB0,0x20,0)); tick(3); print("fader 1 (hat row) -> hat vel", [n[3] for n in clip.notes if n[0]==42 and n[1]==0.0])
u0.receive_midi((0xB0,0x01,0x60)); u0.receive_midi((0xB0,0x21,0)); tick(3); print("fader 2 on an empty hat step -> hats", hits(42))
press(0x14,0); print("INC -> layer", SH.step_layer, "(Roll)"); press(0x1B,7); press(0x1B,7); print("DEC x2 -> layer", SH.step_layer, "(Vel: wraps, no Note)")
key(0x19,5,True); u0.receive_midi((0xB0,0x4C,0x41)); key(0x19,5,False); tick(3); t,b,s=screen(); print("OPTION + Tab > -> window", SH.drum_win, "|", t)
key(0x19,5,True); u0.receive_midi((0xB0,0x4C,0x41)); u0.receive_midi((0xB0,0x4C,0x41)); key(0x19,5,False); tick(3); print("OPTION + Tab > x2 -> window", SH.drum_win, "(clamped: 5 pads, 3 rows)")
clip.is_playing=True; clip.playing_position=0.26; tick(3); print("playing step 2 -> Rec LEDs", [s for s in range(8) if L.get((s,7))])
clip.is_playing=False
u0.receive_midi((0xB0,0x4C,0x41)); tick(2); print("plain Tab > -> page", SH.step_page)
SH.step_page=0; SH.step_cache=None; SH.drum_win=0; SH.drum_focus=0; tick(2)
key(0x19,5,True); press(0,3); key(0x19,5,False); tick(2); print("OPTION + [SOLO] 1 -> snare mute", rack.drum_pads[38].mute, "|", screen()[0])
key(0x19,5,True); key(0x08,4,True); press(0,1); key(0x08,4,False); key(0x19,5,False); tick(2); print("OPTION + ALT + [SEL] 1 -> kick solo", rack.drum_pads[36].solo, "| focus unchanged", SH.drum_focus)
press(2,7); tick(2); print("Rec 3 press -> step details:", screen()[:2])
press(2,7); print("Rec 3 again -> step_sel", SH.step_sel)
def at(g): return sorted((n[0]) for n in clip.notes if abs(n[1]-g*0.25)<0.01)
key(4,7,True); key(6,7,True); key(6,7,False); key(4,7,False); tick(2); print("Rec 5 held + Rec 7 -> step 7 pitches", at(6), "(step 5 had", at(4), ") |", SH.overlay[0], "| step_sel", SH.step_sel)
SH.lanes=[]; rack.drum_pads[36].chains=[_t.SimpleNamespace(devices=[_t.SimpleNamespace(name="Simpler", parameters=[Param(0.5)])])]
SH.drum_focus=0; routing_n=lambda n: (insts[2][1].receive_midi((0xBE,0,(0,4,1,5,2,6,3,7)[n-1])), insts[2][1].receive_midi((0xBE,1,(0,4,1,5,2,6,3,7)[n-1])), tick(3))
routing_n(1); print("assign list in the drum view ->", u0._lane_lines()); routing_n(1)
press(0x1B,0); [press(0x14,0) for _ in range(1)]; print("F1 PAGE group items (no Octave):", [g[3] for g in u0._menu_groups() if g[0]=="PAGE"]); press(0x1B,0)
SH.drum_focus=1; SH.step_cache=None; press(0x1B,0)
while u0._menu_group()[0]!="DRUM": press(0x14,0)
print("DRUM group ->", screen()[:2])
knob=lambda k,d: (u0.receive_midi((0xB0,0x48+k,(0x40 if d>0 else 0)|8)), tick(2))
knob(0,1); knob(1,1); print("Hits 5, Rotate 1 ->", SH.drum_hits, SH.drum_rot)
press(0x1C,4); print("SELECT 3 (Write) -> snare", hits(38), "|", SH.overlay[0])
press(0x1C,5); print("SELECT 4 (Clear row) -> snare", hits(38), "|", SH.overlay[0])
print("euclid 3/16:", u0._drum_euclid(3,0), "| 4/16 rot 2:", u0._drum_euclid(4,2))
press(0x1B,0)
press(0x1B,0); print("F1 groups:", [g[0] for g in u0._menu_groups()], "| STEPS items", u0._menu_groups()[0][3])
press(0x14,0) if u0._menu_group()[0]!="STEP" else None
u0._menu_turn("drum", -1); print("Drum off -> drum view", u0._drum_on(), "| layer", SH.step_layer)
press(0x1B,0); tick(2); print("menu closed -> clip name", clip.name)
SH.step_clip_seen=None; tick(4); print("clip reopened -> drum_off", SH.drum_off, "| drum view", u0._drum_on())

# a kit wrapped in an Instrument Rack
SH.drum_off=False; outer=_t.SimpleNamespace(name="Wrapper", can_have_chains=True, can_have_drum_pads=False, parameters=[], chains=[_t.SimpleNamespace(devices=[rack])])
trk0.__dict__['devices']=[outer]; clip.name="Beat2"; SH.drum_cache=None; SH.step_clip_seen=None; tick(4)
print("kit inside an Instrument Rack -> drum view", u0._drum_on(), "| pads", len(u0._drum_pads()))
