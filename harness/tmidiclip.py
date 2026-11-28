exec(open("harness/tclip.py").read().split("u0._set_mode(-1); tick(3); drain()")[0])
aclip.__dict__['color_index']=5; aclip.__dict__['ram_mode']=False
for c in (aclip, mclip):
    c.__dict__['is_playing']=False; c.__dict__['is_triggered']=False; c.__dict__['color_index']=3
notes=[[60,0.0,0.25,100,False],[64,0.25,0.25,80,False],[67,0.5,0.25,90,False],[72,0.75,0.5,110,False]]
def rep(t):
    notes[:]=[list(n) for n in t]
exec(open("harness/xnotes.py").read())       # Live 12 note API
x_patch(mclip, lambda: notes, rep)
SONG.view.__dict__['detail_clip']=mclip
u0._set_mode(-1); tick(3); drain()
Clock.t+=1; press(0x0C,1); tick(30); print("MIDI group 1:", lcdl())
u0.receive_midi((0xB0,0x40,0x48)); u0.receive_midi((0xB0,0x40,0x48)); print("Transpose +2 ->", [n[0] for n in notes], lcdl()[42:])
u0.receive_midi((0xB0,0x41,0x08)); print("Velocity -5 ->", [n[3] for n in notes])
u0.receive_midi((0xB0,0x42,0x48)); print("Dynamics +1 ->", [n[3] for n in notes], lcdl()[42:])
u0.receive_midi((0xB0,0x43,0x48)); print("Note length +1 ->", [round(n[2],3) for n in notes])
u0.receive_midi((0xB0,0x46,0x48)); u0.receive_midi((0xB0,0x46,0x48)); print("Swing +2 ->", [round(n[1],4) for n in notes], lcdl())
u0.receive_midi((0xB0,0x47,0x48)); print("Nudge +1 ->", [round(n[1],4) for n in notes], lcdl()[42:])
u0.receive_midi((0xB0,0x45,0x08)); u0.receive_midi((0xB0,0x45,0x08)); press(4,5); print("Strength -2, Quantize ->", calls[-1], lcdl()[42:])
u8.receive_midi((0xB0,0x44,0x48)); print("MIDI group 4:", lcdl())
SONG.view.__dict__['detail_clip']=aclip; tick(4); u8.receive_midi((0xB0,0x44,0x48)); print("audio group 4:", lcdl())
press(4,5,inst=u8); print("press RAM -> ram_mode", aclip.ram_mode)
o=drain(); u0._send_names(); 
