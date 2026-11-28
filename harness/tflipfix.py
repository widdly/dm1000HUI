exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
P=SH.dev_params
u0._set_mode(10); tick(3); u0._toggle_flip(); tick(5); print("flip", SH.flip, "mode", SH.mode)
t1=u0._track(1); vol=t1.mixer_device.volume.value
OPT=lambda f: (setattr(sys.modules["dm1000hui_shared"],"option",True), f(), setattr(sys.modules["dm1000hui_shared"],"option",False))
Clock.t+=1; OPT(lambda: press(0x1B,0)); tick(2); print("F1 -> learning", SH.joy_learn is not None)
u0.receive_midi((0xB0,0x41,0x48)); tick(2); u0.receive_midi((0xB0,0x43,0x48)); tick(2)
print("1) flipped, turn V-pots 2 and 4 -> joystick pair", [q.name for q in SH.joy_map[0][1:]] if SH.joy_map else None,
      "| track 2 volume unchanged", t1.mixer_device.volume.value==vol)
# 2) patch mode flipped: AUX6 + push
u0._set_mode(-1); tick(2)
press(0x17,1); tick(3); print("patch mode", SH.mode, "flip", SH.flip)
t2=u0._track(2); t2.mixer_device.volume.value=0.3
k(0x0C,1); press(2,5); k(0x0C,1,False); tick(2); print("2) patch + flip, AUX6 + push V-pot 3 -> volume unchanged", t2.mixer_device.volume.value==0.3)
Clock.t+=1; press(0x17,1); print("   menu", SH.patch_menu, "mode", SH.mode); Clock.t+=1; press(0x17,1); tick(2); print("   patch exited -> mode", SH.mode)
# 3) device mode flipped, strip with no track: AUX6 + SEL
u0._set_mode(10); tick(2)
ntr=len(SONG.visible_tracks); print("   tracks", ntr)
SH.base=max(0, len(u8._scroll_tracks())-10); [i._rebuild() for i in SH.instances if i._unit is not None]; tick(3)
empty=[s for s in range(8) if u8._track(s) is None]; print("   empty strips on unit 8:", empty)
if empty:
    s=empty[0]; q=u8._mode_param(None,s); q.value=q.max
    k(0x0C,1); press(s,1,inst=u8); k(0x0C,1,False); tick(2)
    print("3) flipped device fader, no track, AUX6 + SEL -> param", q.name, "now", q.value, "(default", getattr(q,'default_value',None), ")")
