exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
m=sys.modules['DM1000HUI.DM1000HUI']
N=sys.modules['DM1000HUI.clipparam']._note_name
SH.step_key=0
for si in range(len(sys.modules['DM1000HUI.stepdefs'].STEP_SCALES)):
    SH.step_scale=si
    print("C %-9s" % u0._step_view_name() if hasattr(u0,"_step_view_name") else "C %-9s" % sys.modules['DM1000HUI.stepdefs'].STEP_SCALES[si][0],
          " ".join("%s->%s" % (N(p), N(u0._snap_pitch(p))) for p in range(60,72) if u0._snap_pitch(p) != p))
# immediate snap on Lock on (C minor), C#3 in the clip
clip.notes.append([61,3.0,0.25,90,False]); SH.step_scale=3; SH.step_key=0
press(0x1B,0); tick(2); vpot(2,1); tick(3)
print("Lock on -> immediately:", SH.overlay, "| C#3 ->", [N(n[0]) for n in clip.notes if n[1]==3.0], "| settings still open", SH.menu)
press(0x1B,0); tick(3); print("close -> overlay", SH.overlay[0])
