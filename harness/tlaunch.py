# Clip launcher view in clip mode (OPTION + AUX6).
exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
import types as _t
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]; u8=insts[1][1]; c0=insts[0][2]
FIRED=[]
class LClip(object):
    def __init__(s, name): s.name=name; s.is_playing=False; s.is_recording=False; s.is_triggered=False; s.is_midi_clip=True; s.is_audio_clip=False; s.muted=False
    def __getattr__(s, n): raise AttributeError(n)
class Slot(object):
    def __init__(s, tr, i, clip=None): s.tr=tr; s.i=i; s.clip=clip; s.is_triggered=False
    @property
    def has_clip(s): return s.clip is not None
    def fire(s):
        FIRED.append((s.tr.name, s.i))
        if s.clip is None and s.tr.arm: s.clip=LClip("rec"); s.clip.is_recording=True
        elif s.clip is not None: s.clip.is_triggered=True
class Scene(object):
    def __init__(s, i): s.i=i
    def fire(s): FIRED.append(("scene", s.i))
T=SONG.visible_tracks
for k,tr in enumerate(T):
    tr.__dict__['clip_slots']=[Slot(tr, i, LClip("c%d.%d" % (k,i)) if (k+i) % 3 == 0 else None) for i in range(6)]
SONG.__dict__['scenes']=[Scene(i) for i in range(6)]
SONG.view.__dict__['highlighted_clip_slot']=None; SONG.view.__dict__['detail_clip']=None
live.Application=_t.SimpleNamespace(get_application=lambda: _t.SimpleNamespace(view=_t.SimpleNamespace(show_view=lambda *a: None)))
tick(30); drain()
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
def grid(inst=u0):
    L=inst._led_state; rows=[]
    for port in (1,3,2):
        rows.append("".join(("#" if (L.get((s,port)) if port!=2 else not L.get((s,port))) else ".") for s in range(8)))
    return " / ".join(rows)
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(3)
print("OPTION+AUX6 -> mode", SH.mode, "launcher", SH.launcher, "| SA", u0._name_cache.get(8), "|", SH.overlay[0])
tick(25); print("2x40", u0._launch_lines())
print("grid strips 1-8 (SEL/SOLO/ON rows):", grid(), "| 9-16:", grid(u8))
print("scribbles", [u0._name_cache.get(s) for s in range(8)])
press(u0,0,1); tick(2); print("SEL 1 (clip c0.0) -> fired", FIRED[-1:], "| selected", SONG.view.selected_track.name, "| detail", SONG.view.detail_clip.name)
for _ in range(4): tick(1); print("   queued: SEL 1 LED", u0._led_state.get((0,1)), end="")
print()
T[1].arm=True; press(u0,1,3); tick(2); print("SOLO 2 (empty, armed) -> fired", FIRED[-1:], "|", SH.overlay[0], "| recording clip", T[1].clip_slots[1].has_clip)
press(u0,2,1); tick(2); print("SEL 3 (empty) ->", SH.overlay[0])
key(0x08,4); press(u0,3,1); key(0x08,4,False); n=len(FIRED); print("ALT + SEL 4 (clip c3.0) -> select only: detail", SONG.view.detail_clip.name, "| fired", FIRED[n:])
key(0x19,5); press(u0,1,2); key(0x19,5,False); print("OPTION + ON 2 -> fired", FIRED[-1:], "|", SH.overlay[0])
u0.receive_midi((0xB0,0x4C,0x41)); tick(2); print("Tab > -> scene", SH.launch_scene, "|", u0._launch_lines()[0], "| grid", grid())
for _ in range(9): u0.receive_midi((0xB0,0x4C,0x41))
print("Tab > x9 -> scene", SH.launch_scene)
print("V-pot ring 1 still clip params:", type(u0._knob_param(None, 0)).__name__)
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(3); print("OPTION+AUX6 -> launcher", SH.launcher, "| SA", u0._name_cache.get(8), "| SEL LEDs = selection", [s for s in range(8) if u0._led_state.get((s,1))])
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(2); press(u0,0x0B,2); tick(2); print("launcher, then PAN -> mode", SH.mode, "launcher", SH.launcher)
HL=[]; c0.set_session_highlight=lambda *a: HL.append(a)
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(2); print("OPTION+AUX6 -> red box", HL[-1:])
u0.receive_midi((0xB0,0x4C,0x01)); tick(2); print("Tab < -> red box", HL[-1:])
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(2); print("launcher off -> red box", HL[-1:])
key(0x19,5); press(u0,0x0C,1); key(0x19,5,False); tick(2); press(u0,0x0B,2); tick(2); print("launcher, then PAN -> red box", HL[-1:])
