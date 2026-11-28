exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
t=u0._track(2)
print("track", t.name, "can_be_armed", getattr(t,'can_be_armed',None), "monitor", getattr(t,'current_monitoring_state','missing'))
if getattr(t,'current_monitoring_state',None) is None: t.__dict__['current_monitoring_state']=1
m0=t.mute
k(2,2,True); tick(1); print("ON down -> mute unchanged", t.mute==m0)
k(2,2,False); tick(2); print("ON released (no turn) -> mute toggled", t.mute!=m0)
m1=t.mute; t.current_monitoring_state=1
k(2,2,True); tick(1); u0.receive_midi((0xB0,0x42,0x48)); tick(1); print("hold ON + turn cw -> monitor", t.current_monitoring_state, "(2 = Off)")
u0.receive_midi((0xB0,0x42,0x48)); tick(1); print("turn cw again -> monitor", t.current_monitoring_state, "(clamped)")
u0.receive_midi((0xB0,0x42,0x08)); u0.receive_midi((0xB0,0x42,0x08)); tick(1); print("turn ccw x2 -> monitor", t.current_monitoring_state, "(0 = In)")
p=t.mixer_device.panning.value
k(2,2,False); tick(2); print("release -> mute unchanged", t.mute==m1, "| pan unchanged", t.mixer_device.panning.value==p)
print("40x2 overlay:", SH.overlay)
r=SONG.return_tracks[0] if SONG.return_tracks else None
t5=u0._track(5); t5.__dict__['can_be_armed']=False; m=t5.mute
k(5,2,True); tick(1); print("track without monitoring: ON down -> muted at once", t5.mute!=m); k(5,2,False); tick(1); print("   release -> unchanged", t5.mute!=m)
