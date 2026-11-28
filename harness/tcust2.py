exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]; u8=insts[1][1]; joy=insts[2][1]
SONG.__dict__['metronome']=False
SH.intro_start=None
tick(100); drain(); lcd={}
def k(z,p,down=True,inst=u0): inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,(0x40 if down else 0)|p))
def press(z,p,hold=0.1,inst=u0):
    k(z,p,True,inst); Clock.t+=hold; k(z,p,False,inst); tick(2)
def show(l):
    o=drain()["DM1000HUI"]
    for b in o:
        if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
    sa=[bytes(b[8:-1]).decode() for b in o if b[0]==0xF0 and b[6]==0x10 and b[7]==8]
    names=[(b[7],bytes(b[8:-1]).decode()) for b in o if b[0]==0xF0 and b[6]==0x10 and b[7]<8]
    print("==",l,"| mode",SH.mode,"assign",SH.cust_assign, "| SA", sa[-1] if sa else "-", "| names", names[:4])
    print("   |%s|\n   |%s|" % ("".join(lcd.get(i," "*10) for i in range(4)),"".join(lcd.get(i," "*10) for i in range(4,8))))

Clock.t+=1; press(0x17,3,hold=1.2); tick(2); show("hold custom key -> assign mode")
u8.receive_midi((0xB0,0x40+2,0x41)); tick(2); show("turn V-pot 11 once -> picked, menu opens")
u8.receive_midi((0xB0,0x40+2,0x48)); tick(2); show("turn V-pot 11 +2 -> menu moves")
u8.receive_midi((0xB0,0x40+2,0x08)); tick(2); show("turn V-pot 11 -1")
t10=SH.instances and None
arm_before=[t.arm for t in SONG.visible_tracks]
Clock.t+=1; press(2,5,inst=u8); tick(25); show("push V-pot 11 -> assigned, back to custom")
print("   custom[10] =", SH.custom[10].name if SH.custom[10] else None, "| arms unchanged", arm_before==[t.arm for t in SONG.visible_tracks])
t=u8._track(2); a=t.arm
Clock.t+=1; press(2,5,inst=u8); tick(2); print("push V-pot 11 in custom mode -> arm toggled", t.arm!=a)
v=SH.custom[10].value; u8.receive_midi((0xB0,0x40+2,0x45)); tick(3); show("turn V-pot 11 +5"); print("   value", v, "->", SH.custom[10].value)
Clock.t+=1; press(0x17,3,hold=1.2); tick(2); u0.receive_midi((0xB0,0x40+1,0x41)); tick(2); show("assign mode, turn V-pot 2")
u8.receive_midi((0xB0,0x40+2,0x41)); tick(2); show("then turn V-pot 11 (already assigned: menu starts at its parameter)")
Clock.t+=1; press(0x1C,3); tick(2); print("ENTER box in assign mode -> still assign mode", SH.cust_assign, "custom[1]", SH.custom[1])
press(2,1,inst=u8); tick(2); print("SEL 11 clears ->", SH.custom[10])

