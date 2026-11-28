exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
u0._set_mode(10); tick(3); SH.lcd_group=0
u8.receive_midi((0xB0,0x45,0x48)); tick(3); print("device mode, turn V-pot 14 -> lcd group", SH.lcd_group, "(expect 3)")
u0._toggle_flip(); tick(30); drain()
Clock.t+=5; tick(5)
for v in (40,50,60):
    u0.receive_midi((0xB0,0x05,v)); u0.receive_midi((0xB0,0x25,0)); tick(1)
print("flipped, move fader 6 -> lcd group", SH.lcd_group, "(expect 1)")
Clock.t+=5; tick(5)
for v in (40,50,60):
    u8.receive_midi((0xB0,0x01,v)); u8.receive_midi((0xB0,0x21,0)); tick(1)
print("flipped, move fader 10 -> lcd group", SH.lcd_group, "(expect 2)")
