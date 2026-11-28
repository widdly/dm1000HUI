exec(open("harness/tdev.py").read().split("tick(30); show(\"startup (pan mode)\")")[0])
called=[]
SONG.__dict__['continue_playing']=lambda: called.append("continue")
SONG.__dict__['start_playing']=lambda: called.append("start")
tick(30); o=drain()
joy=insts[2][1]
print("routing LEDs at start:", [b for b in o["DM1000HUI_3"]])
joy.receive_midi((0xBE,0x00,4)); joy.receive_midi((0xBE,0x01,4)); tick(3); o=drain()
print("button 2 (n 4) -> device:", SONG.view.selected_track.view.selected_device.name, "| LEDs:", o["DM1000HUI_3"])
tick(10); print("idle 1 s on joystick port:", drain()["DM1000HUI_3"])
joy.receive_midi((0xBE,0x00,5)); tick(2); print("button 4 (n 5), no 4th device -> still", SONG.view.selected_track.view.selected_device.name)
u0=insts[0][1]; Clock.t+=1; press(u0,0x0E,4); print("PLAY key calls:", called)
SH=sys.modules['dm1000hui_shared']
dev=SONG.view.selected_track.view.selected_device; q=dev.parameters[5]; q.value=1; SH.lcd_group=1; drain(); tick(2); o=drain()["DM1000HUI"]
print("switch on: LCD ring", [hex(b[2]) for b in o if b[0]==0xB0 and b[1]==0x18], " ENTER LED", [hex(b[2]) for b in o if b[1]==0x2C])
q.value=0; tick(2); o=drain()["DM1000HUI"]; print("switch off: LCD ring", [hex(b[2]) for b in o if b[0]==0xB0 and b[1]==0x18])
