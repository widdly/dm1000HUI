exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import types as _t
calls=[]
class CV(object):
    def show_loop(s): calls.append("show_loop")
class Clip(object):
    def __init__(s, audio):
        s.name="Bass Loop" if audio else "Chords"; s.is_audio_clip=audio; s.is_midi_clip=not audio; s.is_arrangement_clip=False
        s.signature_numerator=4; s.signature_denominator=4; s.looping=True; s.loop_start=0.0; s.loop_end=16.0; s.start_marker=0.0; s.end_marker=16.0
        s.gain=0.4; s.pitch_coarse=0; s.pitch_fine=0; s.warping=True; s.warp_mode=0; s.available_warp_modes=[0,1,2,3,4,6]
        s.launch_mode=0; s.launch_quantization=0; s.legato=False; s.velocity_amount=0.0; s.muted=False; s.view=CV()
        s.canonical_parent=_t.SimpleNamespace(canonical_parent=_t.SimpleNamespace(name="1 Bass"))
    @property
    def position(s): return s.loop_start
    @position.setter
    def position(s, v): L=s.loop_end-s.loop_start; s.loop_start=v; s.loop_end=v+L
    @property
    def gain_display_string(s): return "%.1f dB" % ((s.gain-0.4)*60) if s.gain>0 else "-inf dB"
    def quantize(s,g,a): calls.append(("quantize",g,a))
    def duplicate_loop(s): calls.append("duplicate")
    def crop(s): calls.append("crop")
aclip=Clip(True); mclip=Clip(False)
SONG.view.__dict__['detail_clip']=aclip
import Live as L
vis={}
class AV:
    def show_view(s,n): vis[n]=True
    def is_view_visible(s,n): return vis.get(n,False)
L.Application=_t.SimpleNamespace(get_application=lambda: type("A",(),{"view":AV()})())
def lcdl():
    tick(2); o=drain()["DM1000HUI"]
    for b in o:
        if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
    return "|%s|%s|" % ("".join(lcd.get(i," "*10) for i in range(4)),"".join(lcd.get(i," "*10) for i in range(4,8)))
def names(inst=u0):
    return [n for n in [(b[7],bytes(b[8:-1]).decode()) for b in drain()["DM1000HUI"] if b[0]==0xF0 and b[6]==0x10]]
u0._set_mode(-1); tick(3); drain()
Clock.t+=1; press(0x0C,1); tick(3); print("EDIT TOOL -> mode", SH.mode, "| clip view", vis.get("Detail/Clip"), calls[:1]); print("  ", lcdl())
tick(25); print("  ", lcdl())
u0.receive_midi((0xB0,0x41,0x48)); u0.receive_midi((0xB0,0x41,0x48)); print("turn V2 +2 -> transpose", aclip.pitch_coarse, lcdl())
press(1,5); print("push V2 -> transpose", aclip.pitch_coarse)
press(0,5); print("push V1 (gain) -> gain", round(aclip.gain,3), aclip.gain_display_string)
u8.receive_midi((0xB0,0x40,0x48)); print("turn V9 (launch mode) ->", aclip.launch_mode, lcdl())
u0.receive_midi((0xB0,0x45,0x48)); print("turn V6 (position +1 bar) ->", aclip.loop_start, aclip.loop_end, lcdl())
k(0x08,4); u0.receive_midi((0xB0,0x46,0x48)); k(0x08,4,False); print("ALT + turn V7 (length) ->", aclip.loop_end-aclip.loop_start)
press(4,5); print("push V5 (loop) -> looping", aclip.looping)
SONG.view.__dict__['detail_clip']=mclip; tick(4); print("MIDI clip ->", lcdl())
u8.receive_midi((0xB0,0x44,0x48)); press(4,5,inst=u8); print("V13 grid +1, push -> ", calls[-1], lcdl())
press(5,5,inst=u8); press(6,5,inst=u8); print("push V14, V15 ->", calls[-2:])
u0.receive_midi((0xB0,0x40,0x48)); print("MIDI: turn V1 (gain) ->", lcdl())
arm=[t.arm for t in SONG.visible_tracks]; press(2,5); print("no arming:", arm==[t.arm for t in SONG.visible_tracks])
# flip
SONG.view.__dict__['detail_clip']=aclip; u0._toggle_flip(); tick(30); drain(); Clock.t+=5; tick(3)
for v in (60,70,80): u0.receive_midi((0xB0,0x01,v)); u0.receive_midi((0xB0,0x21,0)); tick(1)
print("flip: fader 2 -> transpose", aclip.pitch_coarse, "| group", SH.clip_group)
for v in (30,40,50): u8.receive_midi((0xB0,0x00,v)); u8.receive_midi((0xB0,0x20,0)); tick(1)
print("flip: fader 9 -> launch", aclip.launch_mode, "| group", SH.clip_group)
u0._toggle_flip(); tick(5)
Clock.t+=1; press(0x0C,1); tick(3); print("EDIT TOOL again -> mode", SH.mode)
Clock.t+=1; press(0x0C,1); tick(3); press(0x0B,2); tick(3); print("clip mode then PAN -> mode", SH.mode)
