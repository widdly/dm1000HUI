exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
import types
calls=[]
for n,v in dict(metronome=False, arrangement_overdub=False, punch_in=False, punch_out=False, session_automation_record=False, session_record=False, loop_start=8.0, loop_length=8.0, current_song_time=12.0).items(): SONG.__dict__[n]=v
for fn in ("re_enable_automation","capture_midi","tap_tempo","set_or_delete_cue","jump_to_next_cue","jump_to_prev_cue"):
    SONG.__dict__[fn]=(lambda f: (lambda: calls.append(f)))(fn)
trk=SONG.visible_tracks[0]; trk.__dict__['current_monitoring_state']=1
class AV(object):
    vis={"Session":True,"Browser":False,"Detail/Clip":True}
    def is_view_visible(s,n): return s.vis.get(n,False)
    def show_view(s,n):
        calls.append("show "+n)
        if n=="Arranger": s.vis["Session"]=False
        if n=="Session": s.vis["Session"]=True
        if n=="Browser": s.vis["Browser"]=True
        if n.startswith("Detail/"): s.vis["Detail/Clip"]= n=="Detail/Clip"
    def hide_view(s,n): calls.append("hide "+n); s.vis[n]=False
sys.modules['Live'].Application=types.SimpleNamespace(get_application=lambda: types.SimpleNamespace(view=AV()))
tick(30); drain(); u0=insts[0][1]; u8=insts[1][1]
def hit(z,p,inst=None):
    Clock.t+=1; press(inst or u0,z,p); tick(3)
    o=drain()["DM1000HUI"]; return [hex(b[2]) for i,b in enumerate(o) if b[1]==0x2C and i and o[i-1][2]==z]
print("ONLINE      metronome", end=" "); l=hit(0x0F,2); print(SONG.metronome, "LED", l[:1])
print("QUICKPUNCH  overdub  ", end=" "); l=hit(0x0F,4); print(SONG.arrangement_overdub, "LED", l[:1])
hit(0x10,1); hit(0x10,4); print("PRE/POST    punch in/out", SONG.punch_in, SONG.punch_out)
SONG.current_song_time=10.0; hit(0x10,2); print("IN at 10    loop", SONG.loop_start, "+", SONG.loop_length, "(end stays 16)")
SONG.current_song_time=20.0; hit(0x10,3); print("OUT at 20   loop", SONG.loop_start, "+", SONG.loop_length)
hit(0x10,0); print("AUDITION    playhead", SONG.current_song_time)
hit(0x17,2); hit(0x18,4); print("AUTO FADER/WRITE  auto-arm", SONG.session_automation_record, " session rec", SONG.session_record)
hit(0x18,2); hit(0x0C,2); hit(0x19,4); hit(0x19,3); hit(0x09,3); hit(0x09,4); hit(0x09,2)
hit(0x19,1); print("MONI STATUS monitoring", trk.current_monitoring_state)
hit(0x09,0); hit(0x09,0); hit(0x08,2); hit(0x08,2); hit(0x08,6)
print("calls:", calls)
hit(0x0F,0); print("RTZ still works ->", SONG.current_song_time)
# ALT fine
pan=SONG.visible_tracks[1].mixer_device.panning; pan.value=0.0
u0.receive_midi((0xB0,0x41,0x41)); a=pan.value
u0.receive_midi((0xB0,0x0F,0x08)); u0.receive_midi((0xB0,0x2F,0x44)); u0.receive_midi((0xB0,0x41,0x41)); b=pan.value-a
u0.receive_midi((0xB0,0x0F,0x08)); u0.receive_midi((0xB0,0x2F,0x04))
print("V-pot click: normal %.4f, with ALT held %.4f" % (a,b))
