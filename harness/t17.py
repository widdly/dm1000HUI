import sys; sys.argv=["sim.py", sys.argv[1], "none"]
exec(open("harness/sim.py").read().split("counts = collections.Counter()")[0])
def tick(n=1):
    for _ in range(n):
        Clock.t += 0.1
        for nm,i,c in insts:
            i.update_display()
            if (0x90,0,0) in c.out: i.receive_midi((0x90,0,0x7F))
def drain():
    r={nm:list(c.out) for nm,i,c in insts}
    for nm,i,c in insts: c.out=[]
    return r
def faders(out): 
    o=[];msb={}
    for b in out:
        if b[0]==0xB0 and b[1]<8: msb[b[1]]=b[2]
        if b[0]==0xB0 and 0x20<=b[1]<0x28: o.append((b[1]-0x20,(msb[b[1]-0x20]<<7)|b[2]))
    return o
tick(30); out=drain()
print("0 dB tracks -> desk raw:", sorted(set(v for s,v in faders(out["DM1000HUI"]))), "(expect 13168 at 0 dB; 0 = empty strips)")
u0=insts[0][1]; vol=SONG.visible_tracks[2].mixer_device.volume
for raw in (16383, 14768, 13168, 9968, 5168, 2768, 0):
    msb,lsb=raw>>7, raw&0x7F
    Clock.t+=1.0
    u0.receive_midi((0xB0,2,msb)); u0.receive_midi((0xB0,0x22,lsb))
    v=vol.value; db=vol.str_for_value(v)
    drain(); tick(5); back=[x for s,x in faders(drain()["DM1000HUI"]) if s==2]
    print("desk raw %5d -> Live %.4f (%s), desk sent back to %s" % (raw, v, db, back or "no move"))
drain(); SONG.start_playing(); o=drain()
print("play LED on port1:", [b for b in o["DM1000HUI"] if b[0]==0xB0 and b[1] in (0x0C,0x2C)][:4], " port2:", [b for b in o["DM1000HUI_2"] if b[1] in (0x0C,0x2C)])
