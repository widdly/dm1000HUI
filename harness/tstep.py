# Step editor phase 1: a mock MIDI clip that really stores notes.
import sys, types
sys.argv=["sim.py", sys.argv[1] if len(sys.argv) > 1 else "dm1000", "none"]
src=open("harness/sim.py").read()
exec(src.split("insts = []")[0])
GQ=types.SimpleNamespace(g_thirtysecond=9, g_sixteenth=8, g_eighth=7, g_quarter=6, g_none=0)
live.Clip=types.SimpleNamespace(GridQuantization=GQ)
live.Application=types.SimpleNamespace(get_application=lambda: types.SimpleNamespace(view=types.SimpleNamespace(show_view=lambda *a: None)))
UNDO=[]
SONG.__dict__['begin_undo_step']=lambda: UNDO.append("begin")
SONG.__dict__['end_undo_step']=lambda: UNDO.append("end")
class CView(object):
    def __init__(s): s.grid_quantization=GQ.g_sixteenth; s.grid_is_triplet=False
    def show_loop(s): pass
class MClip(object):
    def __init__(s, notes, length=8.0):
        s.notes=[list(n) for n in notes]; s.name="Bassline"; s.is_midi_clip=True; s.is_audio_clip=False
        s.looping=True; s.loop_start=0.0; s.loop_end=length; s.start_marker=0.0; s.end_marker=length
        s.is_playing=False; s.playing_position=0.0; s.view=CView(); s.muted=False
        x_patch(s, lambda: s.notes, lambda r: setattr(s, "notes", r))     # Live 12 note API
exec(open("harness/xnotes.py").read())
# A minor-ish riff ending on A: A2 C3 E3 G3 + a C-E-G chord on step 5, a loose note at 1.37
clip=MClip([(57,0.0,0.25,100,False),(60,0.5,0.25,90,False),(64,1.0,0.25,80,False),
            (60,1.25,0.25,70,False),(64,1.25,0.25,70,False),(67,1.25,0.25,70,False),
            (67,2.0,0.25,110,False),(62,2.0+0.13,0.2,60,False),(57,3.5,0.25,100,False)])
exec("insts = []"+src.split("insts = []")[1].split("def kind(b)")[0])
SONG.view.__dict__['detail_clip']=clip; SONG.view.__dict__['highlighted_clip_slot']=None
SONG.visible_tracks[0].__dict__['has_midi_input']=True
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]; u8=insts[1][1]; c0=insts[0][2]
def tick(n=1):
    for _ in range(n):
        Clock.t+=0.1
        for nm,i,c in insts:
            i.update_display()
            if (0x90,0,0) in c.out: i.receive_midi((0x90,0,0x7F))
def drain():
    o={nm:list(c.out) for nm,i,c in insts}
    for nm,i,c in insts: c.out=[]
    return o
def press(z,p,inst=u0,hold=0.05):
    Clock.t+=0.3; inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,0x40|p)); Clock.t+=hold
    inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,p)); tick(2)
def key(z,p,d): inst=u0; inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
def vpot(s, n, inst=u0): inst.receive_midi((0xB0,0x40+s,(0x40 if n>0 else 0)|min(63,abs(n)*8))); tick(1)
lcd={}; names={}
def screen():
    for nm,o in drain().items():
        for b in o:
            if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
            if b[0]==0xF0 and b[6]==0x10: names[(nm,b[7])]=bytes(b[8:-1]).decode()
    top="".join(lcd.get(i," "*10) for i in range(4)); bot="".join(lcd.get(i," "*10) for i in range(4,8))
    strips=[names.get(("DM1000HUI",i),"?") for i in range(8)]+[names.get(("DM1000HUI_2",i),"?") for i in range(8)]
    return top, bot, strips
def notes(): return sorted((n[1],n[0],n[3],n[4]) for n in clip.notes)
tick(60); drain()
press(0x0C,1); tick(3); press(0x0C,1); tick(25)          # [AUX6] clip mode, [AUX6] again: editor
t,b,s=screen(); print("mode", SH.mode, "| grid", SH.step_grid, "| key/scale", SH.step_key, SH.step_scale)
print("2x40 |%s|\n     |%s|" % (t,b)); print("strips", s)
leds=u0._led_state; print("SEL lit", [k for k in range(8) if leds.get((k,1))], "| [ON] lit (accent)", [k for k in range(8) if not leds.get((k,2))], "| SOLO lit", [k for k in range(8) if leds.get((k,3))])
# gate off / on step 1 (A2)
n0=len(clip.notes); press(0,1); print("SEL 1 off ->", len(clip.notes), "notes (was %d)" % n0); press(0,1); print("SEL 1 on again ->", [n for n in notes() if n[0]==0.0])
at=lambda t: [n for n in notes() if abs(n[0]-t)<1e-6]
# pitch: step 3 = beat 0.5 (C3)
vpot(2, 1); vpot(2, 1); tick(1); print("V-pot 3 +2 (C3, chromatic) ->", at(0.5))
press(0x1B,0); tick(2); print("OPTION+AUX6 -> settings", SH.menu, "|", screen()[0])
vpot(2, 1); tick(2); print("settings V-pot 3 -> lock", SH.step_lock); press(0,5); tick(2); print("push -> settings", SH.menu)
vpot(2, 1); tick(1); print("locked V-pot 3 +1 (D3 -> next A pent-min note) ->", at(0.5))
k=SH.alt; key(0x08,4,True); vpot(2,1); key(0x08,4,False); tick(1); print("ALT + V-pot 3 +1 (semitone despite lock) ->", at(0.5))
# chord: step 5 = beat 1.0 (E3), SOLO held + 2 clicks
key(4,3,True); vpot(4,1); vpot(4,1); tick(1); held=screen()[2][4]; key(4,3,False); tick(2); print("SOLO5 + V-pot x2 ->", at(1.0), "| scribble while held", held, "after", screen()[2][4])
press(4,3); print("SOLO5 press -> single:", at(1.0))
# mute: step 1 (A2)
press(0,2); print("ON 1 -> accent:", at(0.0), "| [ON] lit", not u0._led_state.get((0,2)))
press(0,2); print("ON 1 again ->", at(0.0), "| [ON] lit", not u0._led_state.get((0,2)))
# fader on an empty step: step 4 = beat 0.75
u0.receive_midi((0xB0,0x03,0x50)); u0.receive_midi((0xB0,0x23,0x00)); tick(3); print("fader 4 up on empty step ->", at(0.75))
# fader on step 10 (the D3 at 2.13, nearest step 2.25): velocity follows
u8.receive_midi((0xB0,0x01,0x20)); u8.receive_midi((0xB0,0x21,0x00)); tick(3); print("fader 10 ->", at(2.13))
# V-pot push: select step 3
press(2,5); tick(3); print("push V-pot 3 ->", screen()[1])
# paging
Clock.t+=1; u0.receive_midi((0xB0,0x4C,0x41)); tick(3); print("Tab > ->", SH.step_page, "|", screen()[0], "|", screen()[2][:4])
Clock.t+=1; u0.receive_midi((0xB0,0x4C,0x41)); tick(3); print("Tab > on last page ->", SH.step_page, "|", screen()[1])
u0.receive_midi((0xB0,0x4C,0x41)); tick(3); print("Tab > again ->", SH.step_page, "| loop_end", clip.loop_end)
# playhead on page 3 (beats 8-12): position 9.1 = step 37 = strip 5
clip.is_playing=True; clip.playing_position=9.1; drain(); tick(3)
m=[b for b in drain()["DM1000HUI"] if b[0]==0xA0]; print("playhead meters:", sorted(set((b[1],b[2]&0x0F) for b in m if b[2]&0x0F)))
# undo grouping: 3 clicks on one step, pause, 1 click
UNDO[:]=[]; Clock.t+=1; vpot(0,1); vpot(0,1); vpot(0,1); tick(8); vpot(0,1); tick(8); print("undo calls:", UNDO)
# leave
press(0x0C,1); tick(3); print("AUX6 -> mode", SH.mode, "| flip", SH.flip)
