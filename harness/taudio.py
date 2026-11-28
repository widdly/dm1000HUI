exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
# The audio view of the step editor: an audio clip, everything as the clip's own envelopes.
class Env(object):
    def __init__(s, p): s.p=p; s.steps=[]
    def insert_step(s, t, d, v): s.steps.append((t, d, v))
    def value_at_time(s, t):
        v=s.p.value
        for t0,d,val in s.steps:
            if t0 <= t < t0+d: v=val
        return v
envs={}
class AClip(object):
    def __init__(s, track, length=8.0, warping=True):
        s.name="Drum Loop"; s.is_midi_clip=False; s.is_audio_clip=True; s.warping=warping
        s.looping=True; s.loop_start=0.0; s.loop_end=length; s.start_marker=0.0; s.end_marker=length
        s.is_playing=False; s.playing_position=0.0; s.view=CView(); s.muted=False
        s.signature_numerator=4; s.signature_denominator=4
        s.canonical_parent=types.SimpleNamespace(canonical_parent=track)
    def automation_envelope(s, p): return envs.get(id(p))
    def create_automation_envelope(s, p): envs[id(p)]=Env(p); return envs[id(p)]
    def clear_envelope(s, p): envs.pop(id(p), None)
T=SONG.visible_tracks; at=T[1]
for t in T[1:]: t.__dict__['has_midi_input']=False
at.__dict__['devices']=[]; at.__dict__['clip_slots']=[]
mx=at.mixer_device
for p, n in ((mx.volume, "Track Volume"), (mx.panning, "Track Panning"), (mx.sends[0], "A-Reverb"), (mx.sends[1], "B-Delay")):
    p.__dict__['name']=n; p.__dict__['canonical_parent']=mx; p.__dict__['is_quantized']=False
mx.panning.__dict__['str_for_value']=lambda v: "C" if abs(v) < 1e-3 else "%d%s" % (abs(v)*50, "L" if v < 0 else "R")
vol=mx.volume
joy=insts[2][1]
def routing(n, hold=0.1):
    w=(0,4,1,5,2,6,3,7)[n-1]; joy.receive_midi((0xBE,0,w)); Clock.t+=hold; joy.receive_midi((0xBE,1,w)); tick(3)
def fader(st, msb, inst=u0):
    Clock.t+=1.5; tick(2); inst.receive_midi((0xB0,st,msb)); inst.receive_midi((0xB0,0x20+st,0)); tick(3)
def locks(k=0): return {s: round(v,3) for s,v in u0._lane_read(k)["locks"].items()}
def sel_lit(): return [k for k in range(8) if u0._led_state.get((k,1))]
def on_lit(): return [k for k in range(8) if not u0._led_state.get((k,2))]
aclip=AClip(at)
SONG.view.__dict__['detail_clip']=aclip; tick(5)
print("audio clip -> mode", SH.mode, "| audio view", u0._audio_on(), "| lane on faders", SH.lane_sel,
      "| lanes", [p and p.name for p in u0._lanes()][:4])
print("hello:", SH.overlay)
print("fader param:", type(u0._fader_param(None, 0)).__name__, "| menu groups", [g[0] for g in u0._menu_groups()],
      "| STEP items", [g[3] for g in u0._menu_groups() if g[0] == "STEP"], "| PAGE items", [g[3] for g in u0._menu_groups() if g[0] == "PAGE"])
Clock.t+=3; tick(3); t,b,s=screen(); print("2x40 |%s|\n     |%s|" % (t,b)); print("strips", s[:8])
print("[SEL] lit", sel_lit(), "| [ON] lit", on_lit())
# step mute
press(2,1); tick(2); t,b,s=screen()
print("[SEL] 3 -> mute: locks", locks(), "| envelope", id(vol) in envs, "| [SEL] lit", sel_lit(), "| strip 3", s[2])
press(2,1); tick(2); print("[SEL] 3 again -> locks", locks(), "| [SEL] lit", sel_lit())
fader(4, 0x50); v5=locks().get(4); print("fader 5 -> locks", locks(), "| [ON] lit", on_lit())
press(4,1); tick(2); print("[SEL] 5 (set step) -> mute:", locks())
press(4,1); tick(2); print("[SEL] 5 again -> value back:", locks().get(4) == v5, locks())
# V-pots: a second lane (Pan); ALT finer, OPTION every set step on the page; [INC]/[DEC] another lane
vpot(5, 2); t,b,s=screen(); print("V-pot 6 +2 -> pan locks", locks(1), "| volume", locks(), "| strip 6", s[5], "| top", t[:40])
key(0x08,4,True); vpot(5, 1); key(0x08,4,False); print("ALT + V-pot 6 +1 -> pan", locks(1).get(5))
vpot(6, -3); key(0x19,5,True); vpot(0, 1); key(0x19,5,False); print("OPTION + V-pot +1 -> every set pan step:", locks(1))
press(0x14,0); tick(2); print("[INC] ->", SH.overlay, "| V-pot lane", u0._audio_pot_lane())
vpot(0, 5); print("V-pot 1 +5 -> send A locks", locks(2))
press(0x1B,7); tick(2); print("[DEC] -> V-pot lane", u0._audio_pot_lane())
fader(5, 0x60); press(5,2); tick(2); print("fader 6, [ON] 6 -> volume cleared:", locks(), "| pan kept", 5 in locks(1), "| [ON] lit", on_lit())
key(0x19,5,True); press(4,2); key(0x19,5,False); tick(2); print("OPTION + [ON] 5 -> slides", sorted(u0._lane_read(0)["slides"]))
key(0x19,5,True); press(4,5); key(0x19,5,False); tick(2); t,b,s=screen(); print("OPTION + push V5 -> |%s|" % b)
key(0x19,5,True); press(4,5); key(0x19,5,False); tick(2)
press(5,5); tick(2); print("push V6 (pan set) ->", SH.overlay[0], "| pan", locks(1))
press(5,5); tick(2); print("push V6 again ->", SH.overlay[0])
# [SOLO]: accent (the step's Volume above the rest); again: back
press(6,3); tick(2); t,b,s=screen(); print("[SOLO] 7 -> volume", locks(), "| SOLO lit", [k for k in range(8) if u0._led_state.get((k,3))])
press(6,3); tick(2); print("[SOLO] 7 again -> volume", locks(), "| SOLO lit", [k for k in range(8) if u0._led_state.get((k,3))])
press(4,3); tick(2); print("[SOLO] 5 (set, sliding) ->", locks().get(4)); press(4,3); tick(2); print("again -> back", locks().get(4))
press(2,1); tick(2); press(2,3); tick(2); print("[SOLO] on a muted step ->", SH.overlay[0]); press(2,1); tick(2)
# the 2x40 cells over the knobs and the playhead meter
aclip.is_playing=True; aclip.playing_position=1.05; tick(4); t,b,s=screen()
print("cells |%s|\n      |%s|" % (t,b)); print("playhead on step 5 -> meter", u0._meter_cache.get((4,0)))
aclip.is_playing=False; tick(2)
# other lanes: ROUTING 2 = pan; pressing it again goes back to the Volume lane
routing(2); tick(2); print("ROUTING 2 -> lane", SH.lane_sel, "| SELECT ASSIGN cell", u0._name_cache.get(8))
fader(0, 0x20); print("fader 1 on pan -> pan locks", locks(1))
t,b,s=screen(); print("pan strips", s[:4])
routing(2); tick(3); print("ROUTING 2 again -> lane", SH.lane_sel)
# page tools on envelope steps
u0._page_copy(); tick(2); print("Copy page -> volume locks", locks(), "| pan", locks(1), "|", SH.overlay[0])
u0._page_clear(); tick(2); print("Clear page 1 -> volume locks", locks(), "| pan", locks(1), "|", SH.overlay[0])
# a lane removed: the Volume lane comes back on the faders
routing(1, hold=1.2); tick(3); print("hold ROUTING 1 -> lanes", [p and p.name for p in u0._lanes()][:4], "| on faders", SH.lane_sel)
# another audio clip, not warped
SONG.view.__dict__['detail_clip']=AClip(at, 4.0, warping=False); tick(4); print("unwarped clip ->", SH.overlay)
# back to the MIDI clip: the note editor again
SONG.view.__dict__['detail_clip']=clip; tick(4)
print("MIDI clip -> audio view", u0._audio_on(), "| lane", SH.lane_sel, "| fader param", type(u0._fader_param(None, 0)).__name__,
      "| menu", [g[0] for g in u0._menu_groups()][:4])
SONG.view.__dict__['detail_clip']=aclip; tick(4)
Clock.t+=1; press(0x0C,1); tick(3); print("[AUX6] -> mode", SH.mode)
