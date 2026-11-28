import sys
sys.argv=["sim.py", sys.argv[1] if len(sys.argv) > 1 else "dm1000", "none"]
exec(open("harness/sim.py").read().split("random.seed(1)")[0])
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]
def tick(n=1):
    for _ in range(n):
        Clock.t+=0.1
        for name,inst,c in insts:
            inst.update_display()
            for b in c.out:
                if b==(0x90,0,0): inst.receive_midi((0x90,0,0x7F))
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
tick(60)
for n,i,c in insts: c.out=[]
Clock.t+=1; key(0x19,5); key(2,3); key(2,3,False); key(0x19,5,False)
for n,i,c in insts[:2]:
    print(n, "immediately:", c.out[:40])
tick(10)
print("soloed:", [t.solo for t in SONG.visible_tracks])
def leds(out):
    z=None; r=[]
    for b in out:
        if b[:2]==(0xB0,0x0C): z=b[2]
        elif b[:2]==(0xB0,0x2C) and (b[2]&0xF)==3: r.append((z, b[2]>>6))
    return r
for n,i,c in insts[:2]: print(n, "solo LEDs sent:", leds(c.out))
