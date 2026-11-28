import sys
src=open("harness/tdev.py").read()
exec(src.split("lcd={}")[0])
ControlSurface.lock_to_device=lambda s,d: None; ControlSurface.unlock_from_device=lambda s,d: None
u0=insts[0][1]; m=sys.modules['DM1000HUI.DM1000HUI']; SH=sys.modules['dm1000hui_shared']
tick(60); drain()
t1=SONG.visible_tracks[1]; t1.devices=[Dev("Delay",8)]; t1.view.selected_device=t1.devices[0]
u0._set_mode(10); tick(3)
print("before lock:", SH.dev.name)
u0.lock_to_device(trk.devices[1]); tick(3); print("locked to EQ Eight:", SH.dev.name, "|", SH.overlay)
SONG.view.selected_track=t1; tick(5); print("select another track ->", SH.dev.name)
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
Clock.t+=1; key(*m.INC_KEY); key(m.INC_KEY[0],m.INC_KEY[1],False); tick(2); print("INC while locked ->", SH.dev.name, "|", SH.overlay)
u0.unlock_from_device(trk.devices[1]); tick(3); print("unlocked ->", SH.dev.name)
# shutdown
c=insts[0][2]; c.out=[]; u0.disconnect()
o=c.out; txt=[bytes(b[8:-1]).decode() for b in o if b[0]==0xF0 and b[6]==0x12]
print("shutdown 2x40:", "".join(txt[:4]).strip(), "/", "".join(txt[4:8]).strip())
print("LEDs switched off:", sum(1 for b in o if b[:2]==(0xB0,0x2C)), "| names blanked:", sum(1 for b in o if b[0]==0xF0 and b[6]==0x10), "| fader msgs:", sum(1 for b in o if b[0]==0xB0 and (b[1]<8 or 0x20<=b[1]<0x28)))
