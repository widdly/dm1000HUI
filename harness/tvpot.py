exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
calls=[]
for fn in ("redo","capture_and_insert_scene","stop_all_clips"): SONG.__dict__[fn]=(lambda f:(lambda: calls.append(f)))(fn)
import types
SONG.view.__dict__['selected_scene']=types.SimpleNamespace(fire=lambda: calls.append("scene_fire"))
for n,v in dict(back_to_arranger=True, nudge_up=False, nudge_down=False).items(): SONG.__dict__[n]=v
tick(30); drain(); u0=insts[0][1]; SH=sys.modules['dm1000hui_shared']
t2=SONG.visible_tracks[2]
def k(z,p,down=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if down else 0)|p))
Clock.t+=1; k(2,5); k(2,5,False); print("V-pot 3 push -> arm", t2.arm)
pan=t2.mixer_device.panning; pan.value=0.6
Clock.t+=1; k(8,5); k(2,5); k(2,5,False); k(8,5,False); print("OPTION + push -> pan reset", pan.value, "| arm unchanged", t2.arm)
Clock.t+=1; insts[2][1].receive_midi((0xBE,0,8)); tick(2); print("device mode:", SH.mode==10)
k(2,5); k(2,5,False); print("device-mode push -> arm", t2.arm); k(2,5); k(2,5,False); print("again -> arm", t2.arm)
t2.arm=True; drain(); seq=[]
for i in range(12):
    tick(1); o=drain()["DM1000HUI"]
    seq+=["t%d:%s"%(i,"on" if b[2]&0x40 else "off") for j,b in enumerate(o) if b[1]==0x2C and o[j-1][2]==2 and (b[2]&0x0F)==2]
print("ON led of armed track 3:", seq)
t2.mute=True; tick(3); drain(); tick(12); o=drain()["DM1000HUI"]; print("muted+armed: ON msgs in 1.2 s:", sum(1 for j,b in enumerate(o) if b[1]==0x2C and o[j-1][2]==2 and (b[2]&0x0F)==2)); t2.mute=False
Clock.t+=1; k(8,5); k(4,3); k(4,3,False); k(8,5,False); print("OPTION + SOLO 5 -> soloed:", sum(1 for t in SONG.visible_tracks if t.solo))
Clock.t+=1; k(0x17,4); k(0x17,4,False); print("AUTO SEND -> soloed:", sum(1 for t in SONG.visible_tracks if t.solo))
for t in SONG.visible_tracks[:3]: t.mute=True
Clock.t+=1; k(0x17,5); k(0x17,5,False); print("AUTO MUTE -> muted:", sum(1 for t in SONG.visible_tracks if t.mute))
Clock.t+=1; k(0x0C,6); print("REC/RDY ALL (one armed) -> armed:", sum(1 for t in SONG.visible_tracks if t.arm)); Clock.t+=1; k(0x0C,6); print("again -> armed:", sum(1 for t in SONG.visible_tracks if t.arm))
Clock.t+=1; k(0x17,1); print("AUTO PAN held -> nudge_down", SONG.nudge_down); k(0x17,1,False); print("released ->", SONG.nudge_down)
on=SH.dev.parameters[0]; Clock.t+=1; k(0x17,0); print("AUTO PLUGIN -> device on", on.value)
for z,p in ((8,1),(0x18,5),(0x18,1),(0x18,3),(0x18,0)): Clock.t+=1; k(z,p)
print("calls", calls, "| back_to_arranger", SONG.back_to_arranger)
print("dev before", SH.dev.name); Clock.t+=1; k(8,0); k(0x14,0); k(0x14,0,False); k(8,0,False); tick(3); print("CTRL+INC -> last device", SH.dev.name)
