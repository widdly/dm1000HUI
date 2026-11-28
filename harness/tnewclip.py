exec(open("harness/tclipscroll.py").read().split("Clock.t+=1; press(0x0C,1); tick(30)")[0])
trk.__dict__['has_midi_input']=True
V.highlighted_clip_slot=slots[2]                      # an empty slot (3)
u0._set_mode(-1); tick(3); drain()
Clock.t+=1; press(0x0C,1); tick(10)                   # [AUX6] clip mode
def menu(lab): tick(3); print("%-34s|%s" % (lab, lcdl()[:82]))
Clock.t+=1; press(0x1C,0); menu("INSERT (empty slot 3)")
for _ in range(3): u0.receive_midi((0xB0,0x40,0x08)); 
menu("V-pot 1 +3 clicks")
k(0x08,4); u0.receive_midi((0xB0,0x48,0x08)); k(0x08,4,False); menu("ALT + knob 1 +1")
insts[1][1].receive_midi((0xB0,0x43,0x48)); menu("V-pot 12 -1 (no ALT: bars)")
n=len(calls); press(5,5,inst=insts[1][1]); tick(3)
print("push V-pot 14 -> calls", calls[n:], "| slot 3 clip?", slots[2].has_clip, "| shown", V.detail_clip is slots[2].clip, "|", SH.overlay[0])
# selected slot has a clip -> next free below
slots.append(Slot()); V.highlighted_clip_slot=slots[0]
Clock.t+=1; press(0x1C,0); menu("INSERT on slot 1 (has a clip)")
k(0x08,4); u0.receive_midi((0xB0,0x40,0x01)); k(0x08,4,False); menu("ALT + turn -> beats")
n=len(calls); press(0,5); tick(3); print("push -> calls", calls[n:], "| new clip in slot", [i+1 for i,s in enumerate(slots) if s.has_clip])
Clock.t+=1; press(0x1C,0); tick(2); Clock.t+=1; press(0x1C,0); tick(3); print("INSERT twice -> menu open?", SH.new_clip is not None)
Clock.t+=1; press(0x1C,0); tick(2); Clock.t+=1; press(0x0C,1); tick(3); print("INSERT then AUX6 -> menu open?", SH.new_clip is not None, "| mode", SH.mode)
Clock.t+=1; press(0x0C,1); tick(2); press(0x0C,1); tick(2)   # leave the editor, back into clip mode
slots.append(Slot()); V.highlighted_clip_slot=slots[-1]
Clock.t+=1; press(0x1C,0); tick(2); n=len(calls); k(0x19,5); press(0,5); k(0x19,5,False); tick(2)
print("OPTION + push -> calls", calls[n:], "|", SH.overlay[0])
