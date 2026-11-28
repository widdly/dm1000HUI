exec(open("harness/tbrowse.py").read().split("u0._set_mode(10); tick(3); drain()")[0])
P=SH.dev_params
def sa():
    o=drain()["DM1000HUI"]; x=[bytes(b[8:-1]).decode() for b in o if b[0]==0xF0 and b[6]==0x10 and b[7]==8]; return x[-1] if x else "-"
# banks
SH.custom[0]=P[1]; u0._set_mode(30); tick(3); print("custom bank 1 -> V1", u0._custom_param(0).name, "| SA", sa())
u0.receive_midi((0xB0,0x4C,0x41)); tick(2); print("Tab right -> bank", SH.cust_bank+1, "| V1", u0._custom_param(0), "| SA", sa(), "|", SH.overlay)
Clock.t+=1; k(0x17,3); tick(12); k(0x17,3,False); tick(2); print("assign mode in bank 2 -> SA", sa())
u0.receive_midi((0xB0,0x40,0x48)); tick(1); u0.receive_midi((0xB0,0x40,0x48)); tick(1); press(0,5); tick(3)
print("assign V1 in bank 2 ->", SH.custom[16].name if SH.custom[16] else None, "| bank1 V1 still", SH.custom[0].name)
u0.receive_midi((0xB0,0x4C,0x00)); tick(2); print("Tab left -> bank", SH.cust_bank+1, "V1", u0._custom_param(0).name)
for i in range(12): u0.receive_midi((0xB0,0x4C,0x41)); tick(1)
print("Tab right x12 -> bank", SH.cust_bank+1, "(stops at 8)")
# blink in device mode
u0._set_mode(10); SH.lcd_group=2; seen=set()
for i in range(40):
    tick(1); o=drain()["DM1000HUI"]
    for b in o:
        if b[0]==0xF0 and b[6]==0x12 and b[7]==7: seen.add(bytes(b[8:-1]).decode())
print("device mode, cell 8 of the 40x2 over 4 s ->", sorted(seen), "| groups", (len(P)+3)//4)
# empty track: ASSIGN / COMPARE -> insert
SONG.view.selected_track=SONG.visible_tracks[3]; tick(5); print("empty track, dev ->", SH.dev)
for key,port in (("ASSIGN",1),("COMPARE",7)):
    Clock.t+=1; press(0x1C,port); tick(2); print(key, "on empty track ->", lcd2().split("\n")[0], "| kind", SH.browse and SH.browse["kind"], "autoload", SH.browse and SH.browse["autoload"])
    n=len(loaded); press(0,5); u0.receive_midi((0xB0,0x40,0x48)); tick(6); print("   turn: nothing loads", loaded[n:]==[])
    Clock.t+=1; press(0x1C,port); tick(2)
Clock.t+=1; k(0x09,5); tick(12); k(0x09,5,False); tick(2); print("EFFECT hold on empty track -> kind", SH.browse and SH.browse["kind"])
