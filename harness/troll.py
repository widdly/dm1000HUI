exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
def layer_to(i):
    while SH.step_layer != i: press(0x14,0); tick(1)
hits=lambda: sorted((round(n[1],4), round(n[2],4), n[3]) for n in clip.notes if n[0]==57 and n[1] < 1.0)
strips=lambda: screen()[2][:6]
layer_to(1); vpot(0,1); tick(2); print("step 1 length -> ", strips()[0], "| notes", hits())      # 1 step -> 1.5
layer_to(2); vpot(0,3); tick(2); print("roll 1/4 on a 1.5-step note ->", strips(), "| hits", len(hits()), hits()[:3], "...", hits()[-1])
layer_to(1); vpot(0,1); tick(2); print("length +1 (2 steps) ->", strips(), "| hits", len(hits()))
layer_to(2); vpot(0,7); tick(2); print("roll -> 1/4 rising ->", strips()[0], "| vels", [h[2] for h in hits()])
press(0,5); tick(2); print("push 1 ->", screen()[1])
vpot(0,-15); tick(2); print("roll off ->", strips()[:3], "| notes", hits())
vpot(0,3); tick(2); print("roll 1/4 again ->", strips()[:3], "| hits", len(hits()))
press(1,1); tick(2); print("SEL on covered step 2 ->", strips()[:3], "| A2 hits now", len(hits()), "| step 2", [ (round(n[1],3),n[0]) for n in clip.notes if abs(n[1]-0.25)<1e-6])
press(1,1); tick(2)                      # step 2 off again: step 1's roll is now 2 hits long
layer_to(1); vpot(0,1); vpot(0,1); tick(2); layer_to(2); print("length 1.5, roll", strips()[0], "hits", len(hits()))
for _ in range(3): vpot(0,-7)
tick(2); print("roll turned off ->", strips()[:3], "| notes", hits())
