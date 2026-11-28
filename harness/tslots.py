exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
t0,t1=SONG.visible_tracks[0],SONG.visible_tracks[1]
t1.devices=[Dev("Delay",12), Dev("Chorus",10)]; t1.view.selected_device=t1.devices[0]
tick(30); drain(); joy=insts[2][1]; u0=insts[0][1]; SH=sys.modules['dm1000hui_shared']
def routebtn(k, hold=0.1):
    n=(0,4,1,5,2,6,3,7,8)[k]; joy.receive_midi((0xBE,0,n)); Clock.t+=hold; joy.receive_midi((0xBE,1,n)); tick(2)
def leds(n=12):
    seq=[]
    for _ in range(n):
        tick(1); o=drain()["DM1000HUI_3"]
        for b in o: seq.append(("%s%s" % ("D" if b[2]==8 else str((0,4,1,5,2,6,3,7).index(b[2])+1), "+" if b[1]==0 else "-")))
    return seq
def st(l): print("%-36s controls=%-8s appointed=%-8s active=%s slots=%s mode=%s" % (l, SH.dev.name, SONG.appointed_device.name, SH.active_slot, [d.name if d else "-" for d in SH.slots[:3]], SH.mode))
st("start (free hand, Trk0 Reverb selected)")
routebtn(0); st("slot 1 pressed (empty) -> lock Reverb")
SONG.view.selected_track=t1; tick(3); st("select track 2 in Live (Delay)")
routebtn(1); st("slot 2 pressed -> lock Delay")
SONG.view.selected_track=t0; tick(3); st("select track 1 in Live")
routebtn(0); st("slot 1 -> back to Reverb")
print("   LEDs over 1.2 s:", leds())
routebtn(8); st("DIRECT -> free hand (follows selection)")
routebtn(1); routebtn(0); st("slot 2 then slot 1")
Clock.t+=1; press(u0,0x0D,2); tick(3); st("INC (from slot 1's Reverb)")
routebtn(1, hold=1.2); st("hold slot 2 -> cleared")
routebtn(1); st("slot 2 again (empty) -> lock selected")
Clock.t+=1; press(u0,0x0B,2); tick(2); st("PAN key -> pan mode, slot stays")
