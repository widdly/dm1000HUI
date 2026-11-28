exec(open("harness/tlocks.py").read().split("routing(3); tick(2)")[0])
routing(3); tick(2); press(0,5); press(0,5); tick(3); Clock.t+=1.5; tick(2)
def fader(s, hi):
    u0.receive_midi((0xB0,s,hi)); u0.receive_midi((0xB0,0x20+s,0x00)); tick(3); Clock.t+=1
fader(1,0x60); n=len(UNDOLOG); print("first lock: writes", [x for x in UNDOLOG])
fader(4,0x20); print("2nd lock: new writes", UNDOLOG[n:]); n=len(UNDOLOG)
fader(4,0x30); print("move lock 5: new writes", UNDOLOG[n:]); n=len(UNDOLOG)
key(0x19,5,True); press(1,2); key(0x19,5,False); tick(3); Clock.t+=1
d=u0._lane_read(2); print("OPTION+[ON]2 -> slides", sorted(d["slides"]), "locks", {k: round(v,2) for k,v in d["locks"].items()}, "| writes", UNDOLOG[n:]); n=len(UNDOLOG)
key(0x19,5,True); tick(2); print("OPTION held: [ON] lit (slide)", [k for k in range(8) if not u0._led_state.get((k,2))]); key(0x19,5,False)
fader(2,0x70); print("lock 3 (after sliding 2): writes", UNDOLOG[n:]); n=len(UNDOLOG)
d=u0._lane_read(2); print("slides", sorted(d["slides"]), "locks", sorted(d["locks"]))
press(4,2); tick(3); Clock.t+=1; print("[ON]5 unlock -> writes", UNDOLOG[n:], "locks", sorted(u0._lane_read(2)["locks"])); n=len(UNDOLOG)
key(0x19,5,True); press(6,2); key(0x19,5,False); tick(3); print("OPTION+[ON] unlocked step ->", SH.overlay)
key(0x19,5,True); routing(3); key(0x19,5,False); tick(2); print("unlock page -> locks", u0._lane_read(2)["locks"], "| envelope", id(cut) in envs)
