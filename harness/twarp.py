exec(open("harness/taudio.py").read().split("# step mute")[0])
# Nudge / Stretch in the audio view: the clip's warp markers.
import sys, types as _t
class WM(object):
    def __init__(s, beat_time, sample_time): s.beat_time=beat_time; s.sample_time=sample_time
sys.modules['Live'].Clip=_t.SimpleNamespace(WarpMarker=WM)
# A 2-bar loop at 120 bpm (0.5 s a beat), 44.1 kHz: markers at the start and the end.
aclip.sample_rate=44100.0; aclip.sample_length=int(8*0.5*44100)
aclip.warp_markers=[WM(0.0, 0.0), WM(8.0, 4.0)]
def _sec(b):
    m=sorted(aclip.warp_markers, key=lambda w: w.beat_time)
    for a, c in zip(m, m[1:]):
        if b <= c.beat_time or c is m[-1]:
            return a.sample_time + (b-a.beat_time)*(c.sample_time-a.sample_time)/(c.beat_time-a.beat_time)
aclip.beat_to_sample_time=lambda b: _sec(b)*aclip.sample_rate
def _add(w):
    assert all(abs(x.beat_time-w.beat_time) > 1e-9 for x in aclip.warp_markers), "marker there already"
    aclip.warp_markers=sorted(aclip.warp_markers+[w], key=lambda x: x.beat_time)
def _move(b, d):
    m=aclip.warp_markers; i=[k for k, w in enumerate(m) if abs(w.beat_time-b) < 1e-9][0]
    assert (i == 0 or m[i-1].beat_time < b+d) and (i == len(m)-1 or b+d < m[i+1].beat_time), "crossed a marker"
    m[i].beat_time=b+d
aclip.add_warp_marker=_add; aclip.move_warp_marker=_move
def marks(): return [(round(w.beat_time,4), round(w.sample_time,3)) for w in aclip.warp_markers]
LOG=[]
for _i in insts: _i[1].log_message=LOG.append
def tail(): return [l for l in LOG if "warp" in l][-1:]
SH.audio_pot=None
press(0x14,0); tick(2); press(0x14,0); tick(2); print("[INC] x2 ->", SH.overlay, "| V-pot lane", u0._audio_pot_lane())
press(0x14,0); tick(2); print("[INC] -> V-pot lane", u0._audio_pot_lane(), "(no Stretch: back to the first lane)")
press(0x1B,7); tick(2); print("[DEC] -> V-pot lane", u0._audio_pot_lane())
Clock.t+=3; tick(3); t,b,s=screen(); print("strips", s[:8])
vpot(4, 2); t,b,s=screen(); print("Nudge V-pot 5 +2 -> markers", marks()); print("  log", tail()); print("  strip 5", s[4], "| ring", round(u0._audio_ring_frac(4),3))
n=len(LOG); vpot(4, 1); print("  V-pot 5 +1 again: log lines added", len(LOG)-n)
key(0x08,4,True); vpot(4, 1); key(0x08,4,False); print("ALT + V-pot 5 +1 -> step 5 marker", marks()[2])
for _ in range(6): vpot(4, 7)
print("V-pot 5 far right -> held at 48% of a step:", marks()[2], "| text", u0._warp_text("nudge", 4, 6))
for _ in range(12): vpot(4, -7)
print("V-pot 5 far left ->", marks()[2], u0._warp_text("nudge", 4, 6))
key(0x19,5,True); press(4,5); key(0x19,5,False); tick(2); t,b,s=screen(); print("OPTION + push V5 -> |%s|" % b)
key(0x19,5,True); press(4,5); key(0x19,5,False); tick(2)
press(4,5); tick(2); print("push V5 ->", SH.overlay[0], "| markers", marks())
press(4,5); tick(2); print("again ->", SH.overlay[0])
# a neighbour nudged towards it: the marker stops short of it
for _ in range(8): vpot(5, -7)
for _ in range(8): vpot(4, 7)
print("step 6 far left, then step 5 far right -> 5 at", marks()[2][0], "| 6 at", marks()[3][0], "(gap kept)")
press(4,5); press(5,5); tick(2)
# OPTION: every step at the same place in the beat (V-pot 2: the second 16th of each beat = swing)
key(0x19,5,True); vpot(1, 2); key(0x19,5,False)
print("OPTION + V-pot 2 +2 -> moved:", [round(w.beat_time,4) for w in aclip.warp_markers if abs(w.beat_time*4-round(w.beat_time*4)) > 1e-6])
t,b,s=screen(); print("strips", s[:8])
# an unwarped clip
aclip.warping=False; vpot(0, 1); print("unwarped: V-pot ->", SH.overlay, "| scribble", u0._audio_scribble(0))
aclip.warping=True
# Live refuses a move: logged and shown, no crash
aclip.move_warp_marker=lambda b, d: (_ for _ in ()).throw(RuntimeError("Invalid warp marker"))
vpot(5, 1); print("move refused ->", SH.overlay, "| log", tail())
press(0x1B,7); tick(2); print("[DEC] -> V-pot lane", u0._audio_pot_lane())
