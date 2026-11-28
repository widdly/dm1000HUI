import sys
sys.argv=["sim.py", sys.argv[1] if len(sys.argv) > 1 else "dm1000", "none"]
exec(open("harness/sim.py").read().split("random.seed(1)")[0])
u0=insts[0][1]; c0=insts[0][2]
# model Live's accumulation (ControlSurface._send_midi with optimized)
ACC={"on":False,"d":{},"l":[],"n":0}
def acc_send(s, b, optimized=True):
    if ACC["on"]:
        e=(ACC["n"],(s,tuple(b)))
        if optimized and b[0]!=0xF0: ACC["d"][(id(s),b[0],b[1])]=e
        else: ACC["l"].append(e)
        ACC["n"]+=1
    else: s._c_instance.out.append(tuple(b))
def flush():
    for _,(s,b) in sorted(ACC["l"]+list(ACC["d"].values()), key=lambda e:e[0]): s._c_instance.out.append(b)
    ACC.update(on=False,d={},l=[],n=0)
ControlSurface._send_midi=acc_send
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
Clock.t+=1; key(0x19,5)
ACC["on"]=True; key(2,3); flush()
key(2,3,False); key(0x19,5,False)
z=None; lit=[]
for b in c0.out:
    if b[:2]==(0xB0,0x0C): z=b[2]
    elif b[:2]==(0xB0,0x2C) and b[2]==0x43: lit.append(z)
print("solo LEDs lit on port 1 (strips 0-7 expected):", sorted(set(lit)))
