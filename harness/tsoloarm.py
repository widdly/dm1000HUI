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
            c.out=[]
def key(z,p): Clock.t+=0.5; u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,0x40|p)); u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,p)); tick(2)
tick(60); T=SONG.visible_tracks
for t in T: t.__dict__['is_part_of_selection']=False; t.__dict__['can_be_armed']=True; t.__dict__.setdefault('arm',False)
sol=lambda: [i for i,t in enumerate(T) if t.solo]
key(1,3); print("solo 2:", sol())
key(3,3); print("solo 4 (not exclusive):", sol())
SONG.__dict__['exclusive_solo']=True; key(5,3); print("solo 6 (exclusive):", sol())
key(5,3); print("unsolo 6:", sol())
SONG.__dict__['exclusive_solo']=False
for i in (2,3,4): T[i].__dict__['is_part_of_selection']=True
key(3,3); print("solo 4, Live multi-selection 3-5:", sol())
key(0,3); print("solo 1 (not in the multi-selection):", sol())
key(3,5); print("arm via V-pot 4, multi 3-5:", [i for i,t in enumerate(T) if t.arm])
SONG.__dict__['exclusive_arm']=True
for i in (2,3,4): T[i].__dict__['is_part_of_selection']=False
key(6,5); print("arm 7 (exclusive arm):", [i for i,t in enumerate(T) if t.arm])
key(2,2); print("mute 3, still multi? (mute is single):", [i for i,t in enumerate(T) if t.mute])
