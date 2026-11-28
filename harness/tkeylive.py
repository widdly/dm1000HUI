exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
# Key from Live (Live 12's song key and scale), Default velocity, the church modes.
def knob(k, d): u0.receive_midi((0xB0,0x48+k,(0x40 if d>0 else 0)|min(63,abs(d)*8))); tick(2)
def menu_lines(): return u0._menu_lines()
SONG.__dict__.update(root_note=2, scale_intervals=(0, 2, 3, 5, 7, 9, 10), scale_name="Dorian", scale_mode=False)
press(0x1B,0); tick(2); print("[F1] -> NOTES:", menu_lines())
press(0x1C,2); tick(2); print("SELECT 1 (Key) -> key/scale", SH.step_key, SH.step_scale, "|", SH.overlay)
SONG.__dict__.update(scale_intervals=(0, 2, 4, 6, 8, 10), scale_name="Whole Tone")
press(0x1C,3); tick(2); print("Whole Tone in Live, SELECT 2 ->", SH.overlay, "| still", SH.step_key, SH.step_scale)
knob(3, -3); print("knob 4 -3 -> Def vel", menu_lines()[1][30:40].strip())
knob(3, 2); knob(3, -9); print("+2, -9 -> Def vel", menu_lines()[1][30:40].strip())
press(0x1B,0); tick(2); print("[F1] closes -> clip name", clip.name)
vpot(3, 1); tick(2); print("V-pot 4 on an empty step -> velocity", [n[3] for n in clip.notes if abs(n[1]-0.75) < 1e-6])
# another clip, no tag, Live's Scale Mode on: its key and scale instead of the guess
SONG.__dict__.update(root_note=7, scale_intervals=(0, 2, 4, 5, 7, 9, 10), scale_name="Mixolydian", scale_mode=True)
other=MClip([[67,0.0,0.25,100,False],[71,1.0,0.25,100,False]]); other.name="Riff"
SONG.view.__dict__['detail_clip']=other; tick(5)
print("untagged clip, Scale Mode on ->", SH.step_key, SH.step_scale, "|", SH.overlay)
SONG.__dict__['scale_mode']=False
SONG.view.__dict__['detail_clip']=MClip([[67,0.0,0.25,100,False],[71,1.0,0.25,100,False]]); tick(5)
print("Scale Mode off -> guessed", SH.step_key, SH.step_scale, "|", SH.overlay[1])
SONG.view.__dict__['detail_clip']=clip; tick(5)
print("back to the tagged clip -> def vel", SH.step_defvel + 1, "| key/scale", SH.step_key, SH.step_scale)
