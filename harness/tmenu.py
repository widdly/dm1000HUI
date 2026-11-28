# The [F1] settings menu outside the step editor (pan mode).
exec(open("harness/troute.py").read().split("tick(30); o=drain()")[0])
SH=sys.modules['dm1000hui_shared']; u0=insts[0][1]; u8=insts[1][1]
for k,v in dict(tempo=120.0, groove_amount=1.0, swing_amount=0.0, metronome=False, clip_trigger_quantization=4,
                midi_recording_quantization=0, arrangement_overdub=False, session_automation_record=True).items():
    SONG.__dict__[k]=v
tick(30); drain()
def F1(): press(u0,0x1B,0); tick(2)
def vp(inst, s, d): inst.receive_midi((0xB0,0x40+s,(0x40 if d>0 else 0)|8)); tick(2)
def knob(k, d): u0.receive_midi((0xB0,0x48+k,(0x40 if d>0 else 0)|8)); tick(2)
def lines(): return u0._menu_lines()
def names(inst): return [inst._menu_scribble(s) for s in range(8)]
F1(); print("F1 -> menu", SH.menu, "| 2x40", lines(), "| cell 8", u0._menu_short())
print("scribbles 1-8", names(u0), "| 9-16", names(u8))
knob(0, 1); knob(0, 1); print("knob 1 x2 -> tempo", SONG.tempo)
SH.option=True; knob(0, -1); SH.option=False; print("OPTION + knob 1 -> tempo", SONG.tempo)
vp(u0, 3, 1); print("V-pot 4 -> metronome", SONG.metronome, "| ENTER 4 lit", u0._is_on(u0._menu_cells()[3]))
vp(u0, 4, 1); print("V-pot 5 (Launch Q) -> group", u0._menu_group()[0], "| launch q", SONG.clip_trigger_quantization, "|", lines()[1][:30])
vp(u0, 6, -1); print("V-pot 7 down -> play new", SH.new_clip_play)
press(u0,0x14,0); tick(2); print("INC -> group", u0._menu_group()[0], "|", lines()[0])

vp(u8, 0, 1); print("V-pot 9 -> rec quant", SONG.midi_recording_quantization, "| V-pot 10 ->", end=" "); vp(u8,1,1); print("overdub", SONG.arrangement_overdub)
press(u0,0x14,0); tick(2); print("INC at last group -> still", u0._menu_group()[0])
u0.receive_midi((0xB0,0x4C,0x01)); tick(2); print("Tab < -> group", u0._menu_group()[0])
print("ring V-pot 1 (tempo)", u0._ring_value(u0._knob_param(None, 0)))
F1(); print("F1 -> menu", SH.menu, "| cell 8 back to", u0._menu_short() if SH.menu else "mode")
F1(); print("reopen -> same group", u0._menu_group()[0])
press(u0,0,5); tick(2); print("V-pot push -> menu", SH.menu)
SH.option=True; F1(); SH.option=False; print("OPTION + F1 -> joystick learn", SH.joy_learn, "| menu", SH.menu)
F1(); print("F1 while assigning -> learn", SH.joy_learn, "| menu", SH.menu)
