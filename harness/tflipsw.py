exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
P=SH.dev_params
class LiveQ(object):        # behaves like Live: a quantized parameter floors a value in between
    def __init__(s, name, lo, hi, v): s.name=name; s.min=lo; s.max=hi; s._v=v; s.is_quantized=True; s.is_enabled=True
    @property
    def value(s): return s._v
    @value.setter
    def value(s, x): s._v=float(int(x))
    def str_for_value(s, x): return "On" if x else "Off"
sw=LiveQ("Filter On",0.0,1.0,0.0); P[1]=sw          # V-pot / fader 2 in device page 1
u0._set_mode(10); u0._toggle_flip(); tick(30); drain(); Clock.t+=5; tick(3)
def move(vals):
    out=[]
    for v in vals:
        u0.receive_midi((0xB0,0x01,v)); u0.receive_midi((0xB0,0x21,0)); tick(1); out.append(sw.value)
    return out
print("push fader 2 up from bottom:", move([20,40,60,70,90,110]))
o=drain()["DM1000HUI"]; print("  motor moves while moving:", [b for b in o if b[0]==0xB0 and b[1] in (1,0x21)][:2])
tick(15); o=drain()["DM1000HUI"]; print("  after release, fader set to:", [(b[2]) for b in o if b[0]==0xB0 and b[1]==1])
Clock.t+=3; tick(3); print("pull it down:", move([90,70,50,30,10]))
