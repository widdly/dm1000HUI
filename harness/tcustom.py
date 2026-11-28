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
# PLAY toggle
SONG.is_playing=True; press(0x0E,4); print("PLAY while playing -> playing", SONG.is_playing)
# AUX6 + push reset
t2=SONG.visible_tracks[2]; pan=t2.mixer_device.panning; pan.value=0.5; arm0=t2.arm
k(0x19,5); press(2,5); k(0x19,5,False); print("OPTION + push -> pan", pan.value, "arm unchanged", t2.arm==arm0)
# joystick Y inverted
OPT=lambda f: (setattr(sys.modules["dm1000hui_shared"],"option",True), f(), setattr(sys.modules["dm1000hui_shared"],"option",False))
u0._set_mode(10); tick(3); Clock.t+=1; OPT(lambda: press(0x1B,0)); u0.receive_midi((0xB0,0x48,0x48)); u0.receive_midi((0xB0,0x49,0x48)); tick(2)
P=SH.dev.parameters; joy.receive_midi((0xBE,3,127)); print("joystick forward (127) -> Y param", P[2].value, "(inverted: 0.0)")
# custom assign
Clock.t+=1; press(0x17,3,hold=1.2); tick(2); show("hold custom key -> assign mode")
u8.receive_midi((0xB0,0x40+2,0x41)); tick(2); show("turn V-pot 11 (picked)")
Clock.t+=1; press(2,5,inst=u8); tick(2); show("push V-pot 11 -> assigned")
print("   custom[10] =", SH.custom[10].name if SH.custom[10] else None)
o=None
Clock.t+=1; press(0x17,3); tick(25); show("short press -> custom mode")
v=SH.custom[10].value; u8.receive_midi((0xB0,0x40+2,0x45)); tick(3); show("turn V-pot 11 +5"); print("   value", v, "->", SH.custom[10].value)
# SEL clears in assign mode
Clock.t+=1; press(0x17,3,hold=1.2); tick(2); press(2,1,inst=u8); print("SEL 11 in assign mode -> custom[10]", SH.custom[10]); 
# DIRECT radio
Clock.t+=1; press(0x0B,2); tick(3); print("PAN -> mode", SH.mode, "| DIRECT LED", joy._route_led_state[8])
joy.receive_midi((0xBE,0,8)); joy.receive_midi((0xBE,1,8)); tick(3); print("DIRECT -> mode", SH.mode, "| DIRECT LED", joy._route_led_state[8])
# metronome LED flashing
SONG.is_playing=True; SONG.current_song_time=0.0; seq=[]
for i in range(10):
    SONG.current_song_time+=0.2; tick(1); o=drain()["DM1000HUI"]
    seq+=["%d:%s"%(i,"on" if b[2]&0x40 else "off") for j,b in enumerate(o) if b[1]==0x2C and o[j-1][2]==0x0F and (b[2]&0x0F)==2]
print("metronome off, playing:", seq)
SONG.metronome=True; seq=[]
for i in range(10):
    SONG.current_song_time+=0.2; tick(1); o=drain()["DM1000HUI"]
    seq+=["%d:%s"%(i,"on" if b[2]&0x40 else "off") for j,b in enumerate(o) if b[1]==0x2C and o[j-1][2]==0x0F and (b[2]&0x0F)==2]
print("metronome on, playing: ", seq)
