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
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
tick(60); T=SONG.visible_tracks
Clock.t+=1; key(1,1); key(3,1); key(3,1,False); key(1,1,False); tick(3)
print("hold SEL2 + press SEL4 -> selected", T.index(SONG.view.selected_track), "| list", [T.index(x) for x in SH.selected])
c0.out=[]; tick(2)
print("SEL LEDs lit:", [s for s in range(8) if u0._led_state.get((s,1))])
key(3,3); key(3,3,False); tick(2); print("SOLO strip4 -> soloed:", [i for i,t in enumerate(T) if t.solo])
