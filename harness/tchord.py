exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
at=lambda t: [n[1] for n in notes() if abs(n[0]-t)<1e-6]
def chord_on(s, clicks):
    key(s,3,True)
    for _ in range(abs(clicks)): vpot(s, 1 if clicks > 0 else -1)
    tick(2); t,b,st=screen(); return t,b,st[s]
print("== lock off, E3 on step 5")
for n in (1,1,1):
    t,b,sc=chord_on(4,n); key(4,3,False); tick(1)
t,b,sc=chord_on(4,0); print(" |%s|\n |%s| strip %r notes %s" % (t,b,sc,at(1.0))); key(4,3,False); tick(2)
t,b,sc=chord_on(4,6); print(" +6 |%s|\n    |%s| strip %r notes %s" % (t,b,sc,at(1.0))); key(4,3,False); tick(2)
press(4,3); print(" SOLO press -> single", at(1.0))
print("== lock on (A pent min guessed -> set A Minor)")
SH.step_scale=3; SH.step_lock=True
for n in range(1,7):
    t,b,sc=chord_on(4,1 if n>1 else 1); key(4,3,False); tick(1)
    t2,b2,st2=screen()
    print(" step %d: %-40s | notes %s" % (n, t, at(1.0)))
print(" list line |%s|" % chord_on(4,0)[1]); key(4,3,False); tick(2)
print("== leave the editor with [PAN]")
drain(); press(0x0B,2); tick(3)
o=drain()["DM1000HUI"]
print(" faders sent:", [(b[1],b[2]) for b in o if b[0]==0xB0 and b[1]<8][:8])
print(" SEL LEDs off for steps:", u0._led_state.get((0,1)), "| mode", SH.mode)
