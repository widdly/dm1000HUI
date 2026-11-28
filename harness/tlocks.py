exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
class Env(object):
    def __init__(s, p): s.p=p; s.steps=[]
    def insert_step(s, t, d, v): s.steps.append((t, d, v)); UNDOLOG.append(("step", round(t,3), round(v,3)))
    def value_at_time(s, t):
        v=s.p.value
        for t0,d,val in s.steps:
            if t0 <= t < t0+d: v=val
        return v
UNDOLOG=[]
envs={}
clip.automation_envelope=lambda p: envs.get(id(p))
def _create(p): envs[id(p)]=Env(p); return envs[id(p)]
clip.create_automation_envelope=_create
clip.clear_envelope=lambda p: envs.pop(id(p), None)
T=SONG.visible_tracks; trk0=T[0]; trk0.__dict__['clip_slots']=[]
class Dev(object): pass
dev=Dev(); dev.name="Auto Filter"; dev.canonical_parent=trk0
cut=Param(0.5, 0.0, 1.0); cut.__dict__['name']="Frequency"; cut.__dict__['canonical_parent']=dev; cut.__dict__['is_quantized']=False
cut.str_for_value=lambda v: "%.0fHz" % (20+v*19980)
dev.parameters=[cut]
clip.canonical_parent=types.SimpleNamespace(canonical_parent=trk0)
SONG.view.__dict__['selected_parameter']=None
trk0.__dict__['devices']=[dev]
joy=insts[2][1]
def routing(n, hold=0.1):
    w=(0,4,1,5,2,6,3,7)[n-1]; joy.receive_midi((0xBE,0,w)); Clock.t+=hold; joy.receive_midi((0xBE,1,w)); tick(3)
def leds(): return joy._route_led_state
routing(3); tick(2); print("ROUTING 3 (empty) ->", screen()[0][:40], "| assign", SH.lane_assign)
press(0,5); press(0,5); tick(3); print("push (Auto Filter), push (Frequency) -> lane", SH.lane_sel, "|", SH.overlay)
Clock.t+=1.5; tick(2)   # (after the motors have moved to the lane)
u0.receive_midi((0xB0,0x01,0x60)); u0.receive_midi((0xB0,0x21,0x00)); tick(3)
print("fader 2 -> locks", SH.lane_cache.get(2) and u0._lane_read(2)["locks"], "| base", round(u0._lane_read(2)["base"],3), "|", SH.overlay[0])
print("[ON] LEDs lit (locked):", [k for k in range(8) if not u0._led_state.get((k,2))])
press(1,2); tick(3); print("[ON] 2 press -> locks", u0._lane_read(2)["locks"], "| envelope", id(cut) in envs)
u0.receive_midi((0xB0,0x04,0x20)); u0.receive_midi((0xB0,0x24,0x00)); tick(3)
u0.receive_midi((0xB0,0x06,0x70)); u0.receive_midi((0xB0,0x26,0x00)); tick(3)
print("faders 5, 7 -> locks", {k: round(v,2) for k,v in u0._lane_read(2)["locks"].items()})
clip.is_playing=True; clip.playing_position=1.55; tick(4); print("playhead on step 7 -> meter", u0._meter_cache.get((6,0)))
key(4,2,True); vpot(4,1); key(4,2,False); tick(2); print("[ON]5 held + V-pot (length) -> still locked:", 4 in u0._lane_read(2)["locks"])
print("ROUTING LEDs:", leds()[:4], "DIRECT", leds()[8])
key(0x19,5,True); routing(3); key(0x19,5,False); tick(2); print("OPTION + ROUTING 3 -> locks", u0._lane_read(2)["locks"], "|", SH.overlay[0])
routing(3); print("ROUTING 3 again -> lane", SH.lane_sel, "| fader param", type(u0._fader_param(None,0)).__name__)
routing(3, hold=1.2); print("hold ROUTING 3 -> lane param", u0._lane_param(2))
print("saved:", u0._lanes_snapshot() if False else "ok")
SH.lanes=[]; routing(1); print('lane 1 empty -> assign list:', screen()[0][:40], '|', screen()[1][:40]); press(0,5); press(0,5)
snap=u0._lanes_snapshot(); print("snapshot:", snap)
SH.lanes=[]; u0._lanes_load(snap); print("reloaded lane 1:", u0._lane_param(0) is cut)
print("tracks in mock song:", hasattr(SONG, "tracks"), "| track ref", u0._track_ref(trk0), "| param ref", u0._param_ref(cut), "| lanes", [(t.name, [p and p.name for p in l]) for t,l in SH.lanes])
