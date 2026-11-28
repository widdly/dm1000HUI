exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
tick(30); drain(); u0=insts[0][1]; u8=insts[1][1]; joy=insts[2][1]; SH=sys.modules['dm1000hui_shared']
lcd={}
def screen():
    for b in drain()["DM1000HUI"]:
        if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
    return "   |"+"".join(lcd.get(k," "*10) for k in range(4))+"|\n   |"+"".join(lcd.get(k," "*10) for k in range(4,8))+"|"
dev=SONG.view.selected_track.view.selected_device; P=dev.parameters
joy.receive_midi((0xBE,2,127)); print("joystick before assign: param1 untouched =", P[1].value)
OPT=lambda f: (setattr(sys.modules["dm1000hui_shared"],"option",True), f(), setattr(sys.modules["dm1000hui_shared"],"option",False))
Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); tick(2); print("F1:"); print(screen())
v=P[2].value; u0.receive_midi((0xB0,0x49,0x48)); tick(2); print("LCD knob 2 turned (X picked, value kept %s):" % (P[2].value==v)); print(screen())
press(joy,0,8) if False else None
Clock.t+=1; joy.receive_midi((0xBE,0,8)); tick(2)   # DIRECT -> device mode
u8.receive_midi((0xB0,0x40+1,0x41)); tick(2); print("V-pot 10 turned (Y picked):"); print(screen())
print("pair:", [ (e[1].name, e[2].name) for e in SH.joy_map])
joy.receive_midi((0xBE,2,1)); joy.receive_midi((0xBE,3,127)); print("joystick X=1,Y=127 ->", P[2].value, P[10].value)
joy.receive_midi((0xBE,2,64)); print("joystick X centre ->", round(P[2].value,3))
SH.joy_on=False; joy.receive_midi((0xBE,2,127)); print("joystick off: X stays", round(P[2].value,3)); SH.joy_on=True
Clock.t+=1; press(u0,0x09,5); tick(3); print("other device (EQ):", SH.dev.name, "pair:", u0._joy_pair()); joy.receive_midi((0xBE,2,127))
Clock.t+=1; press(u0,0x09,5); tick(3); print("back to", SH.dev.name, "pair kept:", u0._joy_pair() is not None)
Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); tick(25); print("F1 twice (cancel):"); print(screen())
