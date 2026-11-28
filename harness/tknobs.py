exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
P=SH.dev_params
SH.custom[0]=P[0]; SH.custom[5]=P[3]; SH.custom[6]=P[4]
for q in (P[0],P[3],P[4]): q.value=0.5
def rings():
    o=drain()["DM1000HUI"]
    return [(b[1]-0x18,hex(b[2])) for b in o if b[0]==0xB0 and 0x18<=b[1]<=0x1B]
u0._set_mode(-1); tick(3); drain()
u0._set_mode(30); tick(3); print("custom mode, nothing turned: rings", rings(), "| knobs", [q and q.name for q in u0._lcd_params()])
u0.receive_midi((0xB0,0x45,0x48)); tick(3); print("turn V-pot 6: rings", rings(), "| knobs", [q and q.name for q in u0._lcd_params()])
v=P[4].value; u0.receive_midi((0xB0,0x4A,0x48)); tick(3); print("LCD knob 3 -> V-pot 7 param", v, "->", P[4].value, "| cust_last", SH.cust_last, "| rings", rings())
print("   lcd:", "|%s|" % "".join(lcd.get(i," "*10) for i in range(4)) if not show("x") else "")
u0._set_mode(10); tick(3); print("device mode: knobs", [q and q.name for q in u0._lcd_params()], "rings", rings())
