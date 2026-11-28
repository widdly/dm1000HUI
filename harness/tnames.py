exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
def names():
    o=drain()["DM1000HUI"]
    return [(b[7],bytes(b[8:-1]).decode()) for b in o if b[0]==0xF0 and b[6]==0x10 and b[7]<4]
u0._set_mode(-1); tick(40); names()
u0._set_mode(10); tick(1); print("DIRECT (device mode) ->", names())
tick(20); print("after 2 s ->", names())
tick(12); print("after 3.2 s ->", names())
u0.receive_midi((0xB0,0x41,0x41)); tick(1); print("turn V-pot 2 ->", names())
tick(35); print("3.5 s later ->", names())
u0._toggle_flip(); tick(40); names(); Clock.t+=5; tick(5); names()
for v in (40,50,60): u0.receive_midi((0xB0,0x01,v)); u0.receive_midi((0xB0,0x21,0)); tick(1)
print("flipped, move fader 2 ->", names())
u0._toggle_flip(); tick(40); names()
Clock.t+=1; press(0x17,3,hold=0.05); tick(40); names(); 
k(0x17,3); tick(12); k(0x17,3,False); tick(2); print("custom assign mode ->", names())
tick(40); print("assign mode after 4 s (stays) ->", names())
