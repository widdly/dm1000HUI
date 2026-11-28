import sys
src=open("harness/tdev.py").read()
exec(src.split("lcd={}")[0])
ControlSurface.lock_to_device=lambda s,d: None; ControlSurface.unlock_from_device=lambda s,d: None
ControlSurface.toggle_lock=lambda s: s.unlock_from_device(None)
u0=insts[0][1]; joy=insts[2][1]; m=sys.modules['DM1000HUI.DM1000HUI']; SH=sys.modules['dm1000hui_shared']
SONG.view.__dict__['select_device']=lambda d: (setattr(SONG.view,'selected_track',[t for t in SONG.visible_tracks if d in t.devices][0]), setattr(SONG.view.selected_track.view,'selected_device',d))
tick(60); drain()
t1=SONG.visible_tracks[1]; t1.devices=[Dev("Delay",8)]; t1.view.selected_device=t1.devices[0]
u0._set_mode(10); tick(3)
def key(k): Clock.t+=0.3; u0.receive_midi((0xB0,0x0F,k[0])); u0.receive_midi((0xB0,0x2F,0x40|k[1])); u0.receive_midi((0xB0,0x0F,k[0])); u0.receive_midi((0xB0,0x2F,k[1])); tick(3)
u0.lock_to_device(trk.devices[1]); SONG.view.selected_track=t1; tick(5); print("locked:", SH.dev.name, "(Live selection: Delay)")
key(m.DEC_KEY); print("DEC 1st ->", SH.dev.name, "|", SH.overlay)
Clock.t+=2.5; key(m.DEC_KEY); print("DEC after 2.8 s ->", SH.dev.name, "|", SH.overlay[1])
key(m.DEC_KEY); tick(3); print("DEC again in time ->", SH.dev.name, "| lock", SH.__dict__.get("live_lock"))
u0.lock_to_device(trk.devices[1]); SONG.view.selected_track=t1; tick(5)
key(m.INC_KEY); key(m.DEC_KEY); print("INC then DEC (different keys) ->", SH.dev.name, "|", SH.overlay[1])
def direct(): Clock.t+=0.3; joy.receive_midi((0xBE,0,8)); joy.receive_midi((0xBE,1,8)); tick(3)
direct(); print("DIRECT 1st ->", SH.dev.name, "|", SH.overlay[1])
direct(); tick(3); print("DIRECT again ->", SH.dev.name, "| lock", SH.__dict__.get("live_lock"))
