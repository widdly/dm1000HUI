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
            if inst is not u0: c.out=[]
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
tick(60); c0.out=[]
Clock.t+=1; key(0x19,5); tick(2); print("PAIR down: option", SH.option, "pin", SH.pin)
t=SONG.visible_tracks[2]; t.mixer_device.volume.value=0.3; key(2,1); key(2,1,False); tick(2); print("PAIR+SEL vol", t.mixer_device.volume.value)
key(0x19,5,False); tick(2); print("PAIR up: option", SH.option, "LED off sent", (0xB0,0x0C,0x19) in c0.out and (0xB0,0x2C,0x05) in c0.out)
c0.out=[]; Clock.t+=1; key(0x08,6); key(0x08,6,False); tick(3); print("EDIT TOOL: pin", SH.pin, "LED on", (0xB0,0x2C,0x46) in c0.out)
Clock.t+=1; key(0x08,6); key(0x08,6,False); tick(3); print("EDIT TOOL again: pin", SH.pin)
key(0x08,5); tick(1); print("DAW OPTION/ALL still OPTION:", SH.option); key(0x08,5,False)
