import sys
sys.argv=["sim.py", sys.argv[1] if len(sys.argv) > 1 else "dm1000", "none"]
exec(open("harness/sim.py").read().split("random.seed(1)")[0])
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]; c0=insts[0][2]
def tick(n=1):
    for _ in range(n):
        Clock.t+=0.1
        for name,inst,c in insts:
            inst.update_display()
            for b in c.out:
                if b==(0x90,0,0): inst.receive_midi((0x90,0,0x7F))
            c.out=[] if inst is not u0 else c.out
tick(60); c0.out=[]
Clock.t+=1; press(u0,0x0C,1); tick(3); print("AUX6 -> mode", SH.mode, "LED on:", ((0xB0,0x0C,0x0C) in c0.out and (0xB0,0x2C,0x41) in c0.out))
c0.out=[]; Clock.t+=1; press(u0,0x0C,1); tick(3); print("AUX6 again -> mode", SH.mode, "LED off:", (0xB0,0x2C,0x01) in c0.out)
Clock.t+=1; press(u0,0x08,6); tick(3); print("EDIT TOOL -> mode", SH.mode)
t=SONG.visible_tracks[2]; t.mixer_device.volume.value=0.3; tick(3)
u0.receive_midi((0xB0,0x0F,0x08)); u0.receive_midi((0xB0,0x2F,0x45))   # OPTION down
press(u0,2,1); tick(3); print("OPTION+SEL vol ->", round(t.mixer_device.volume.value,3), "selected?", SONG.view.selected_track is t)
u0.receive_midi((0xB0,0x0F,0x08)); u0.receive_midi((0xB0,0x2F,0x05)); tick(2)
u0.receive_midi((0xB0,0x0F,0x08)); u0.receive_midi((0xB0,0x2F,0x45)); print("option", SH.option, "track at strip2", u0._track(2) is t, u0._track(2).name if u0._track(2) else None)
press(u0,2,1); tick(3); print("vol", t.mixer_device.volume.value, "fader param", u0._fader_param(t,2))
orig=type(u0)._reset_fader
def rf(self,t,s=None):
    print("reset called", t.name if t else None, s, "param", self._fader_param(t,s), "is vol", self._fader_param(t,s) is t.mixer_device.volume); orig(self,t,s); print(" after", t.mixer_device.volume.value)
type(u0)._reset_fader=rf
press(u0,2,1); tick(3)
