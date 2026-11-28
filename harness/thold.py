exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
calls=[]
for inst in (u0,):
    pass
import types
orig_rs=type(u0)._rack_step
type(u0)._browse_start=lambda self, kind, key=None: calls.append("browse_"+kind)
type(u0)._rack_step=lambda self: calls.append("rack_step")
# custom key: hold, no release yet
Clock.t+=1; k(0x17,3); tick(5); print("custom held 0.5 s -> assign", SH.cust_assign, "mode", SH.mode)
tick(7); print("custom held 1.2 s (still down) -> assign", SH.cust_assign)
k(0x17,3,False); tick(2); print("release -> assign still", SH.cust_assign)
Clock.t+=1; k(0x17,3); tick(3); k(0x17,3,False); tick(2); print("short press -> assign", SH.cust_assign, "mode", SH.mode)
# effect
Clock.t+=1; k(0x09,5); tick(12); print("EFFECT held 1.2 s, still down ->", calls); k(0x09,5,False); tick(2); print("release ->", calls)
Clock.t+=1; k(0x09,5); tick(3); k(0x09,5,False); tick(2); print("EFFECT short ->", calls)
# routing slot 1: fill it, then hold to clear
SH.dev and None
joy.receive_midi((0xBE,0,0)); tick(1); joy.receive_midi((0xBE,1,0)); tick(2); print("slot 1 short -> filled", SH.slots[0] is not None)
joy.receive_midi((0xBE,0,0)); tick(12); print("slot 1 held 1.2 s (still down) -> filled", SH.slots[0] is not None)
joy.receive_midi((0xBE,1,0)); tick(2); print("release -> filled", SH.slots[0] is not None, "active", SH.active_slot)
# custom key: short action on press
SH.cust_assign=False; u0._set_mode(-1); tick(2)
Clock.t+=1; k(0x17,3); tick(1); print("custom key down -> mode", SH.mode, "assign", SH.cust_assign)
tick(11); print("still held 1.2 s -> assign", SH.cust_assign); k(0x17,3,False); tick(2); print("release -> assign", SH.cust_assign)
Clock.t+=1; k(0x17,3); tick(1); print("press in assign mode -> assign", SH.cust_assign, "mode", SH.mode); k(0x17,3,False); tick(2)
