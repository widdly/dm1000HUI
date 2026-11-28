exec(open("harness/tclip.py").read().split("u0._set_mode(-1); tick(3); drain()")[0])
import types as _t
aclip.__dict__['color_index']=5; aclip.__dict__['is_playing']=False; aclip.__dict__['is_triggered']=False
aclip.__dict__['fire']=lambda: (calls.append("fire"), setattr(aclip,'is_playing',True))
aclip.__dict__['stop']=lambda: (calls.append("stop"), setattr(aclip,'is_playing',False))
aclip.__dict__['clear_all_envelopes']=lambda: calls.append("clear_env")
class Slot(object):
    def __init__(s, clip=None): s.clip=clip
    @property
    def has_clip(s): return s.clip is not None
    def create_clip(s, length): calls.append(("create_clip", length)); s.clip=Clip(False)
    def fire(s): calls.append("fire")
# browser mock
class BI(object):
    def __init__(s, name, children=(), loadable=False): s.name=name; s.children=list(children); s.is_loadable=loadable; s.is_device=False; s.is_folder=bool(children); s.is_selected=False
loaded=[]
class Br(object):
    samples=BI("Samples",[BI("Loops",[BI("Beat1.wav",loadable=True),BI("Beat2.wav",loadable=True),BI("Beat3.wav",loadable=True)])]); clips=BI("Clips")
    packs=BI("Packs"); user_library=BI("User Library"); current_project=BI("Current Project"); user_folders=[]; colors=[]
    hotswap_target=None; filter_type=0
    def load_item(s,i): loaded.append((i.name, SONG.view.highlighted_clip_slot))
br=Br()
import Live as L
L.Application=_t.SimpleNamespace(get_application=lambda: type("A",(),{"view":AV(),"browser":br})())
L.Browser=_t.SimpleNamespace(Relation=_t.SimpleNamespace(equal=1), FilterType=_t.SimpleNamespace(samples=5, disabled=0))
trk=SONG.visible_tracks[0]; s0=Slot(aclip); slots=[s0, Slot(Clip(True)), Slot(), Slot()]
trk.__dict__['clip_slots']=slots; trk.__dict__['has_midi_input']=False
SONG.view.__dict__['highlighted_clip_slot']=s0; SONG.view.selected_track=trk
SONG.__dict__['signature_numerator']=4; SONG.__dict__['signature_denominator']=4
u0._set_mode(-1); tick(3); drain()
Clock.t+=1; press(0x0C,1); tick(30)
u8.receive_midi((0xB0,0x40,0x48)); print("group 3:", lcdl())
press(2,5,inst=u8); print("press V11 ->", calls[-1], "|", lcdl()[42:])
press(2,5,inst=u8); press(3,5,inst=u8); print("press V11, V12 ->", calls[-2:], "|", SH.overlay)
u8.receive_midi((0xB0,0x44,0x48)); print("group 4:", lcdl()[42:])
# BYPASS
Clock.t+=1; press(0x1C,6); tick(2); print("BYPASS -> muted", aclip.muted); Clock.t+=1; press(0x1C,6); tick(2)
# ASSIGN: browse samples into this slot
Clock.t+=1; press(0x1C,1); tick(2); print("ASSIGN ->", lcdl()[:42], "| filter", br.filter_type)
press(0,5); tick(2); press(0,5); tick(2); u0.receive_midi((0xB0,0x40,0x48)); tick(6); print("  open Loops, turn -> loaded so far", loaded)
press(0,5); tick(4); print("  press -> loaded", loaded[-1][0], "into slot 1:", loaded[-1][1] is s0, "| browsing", SH.browse is not None, "| filter", br.filter_type)
# COMPARE: auto-load
n=len(loaded); Clock.t+=1; press(0x1C,7); tick(2); press(0,5); tick(2); press(0,5); tick(2)
u0.receive_midi((0xB0,0x40,0x48)); tick(6); u0.receive_midi((0xB0,0x40,0x48)); tick(6); print("COMPARE turn x2 ->", [x[0] for x in loaded[n:]], "|", lcdl()[:42])
Clock.t+=1; press(0x1C,7); tick(2)
# INSERT on audio track: browse into the first empty slot below (slot 3)
n=len(loaded); Clock.t+=1; press(0x1C,0); tick(2); print("INSERT (audio) ->", lcdl()[:42])
press(0,5); tick(2); press(0,5); tick(2); press(0,5); tick(4); print("  loaded", loaded[n:][-1][0], "into slot 3:", loaded[-1][1] is slots[2])
# INSERT on MIDI track
trk.__dict__['has_midi_input']=True; SONG.view.highlighted_clip_slot=s0
Clock.t+=1; press(0x1C,0); tick(2); press(0,5); tick(2); print("INSERT + push (MIDI) ->", calls[-1], "| slot 3 has clip", slots[2].has_clip, "| detail is new", SONG.view.detail_clip is slots[2].clip)
# flip: touch = press on button entries
SONG.view.detail_clip=aclip; aclip.is_playing=False; u0._toggle_flip(); tick(30); drain(); Clock.t+=5; tick(3); n=len(calls)
u8.receive_midi((0xB0,0x0F,2)); u8.receive_midi((0xB0,0x2F,0x40|0x0)); tick(1); print("flipped fader 11 touched ->", calls[n:])
