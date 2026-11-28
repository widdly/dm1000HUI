exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
P=SH.dev_params
class Oct(object):          # like Analog's Octave: not marked quantized, Live keeps whole numbers only
    def __init__(s): s.name="OSC1 Octave"; s.min=-3.0; s.max=3.0; s._v=0.0; s.is_quantized=False; s.is_enabled=True
    canonical_parent=type("D",(),{"class_name":"UltraAnalog"})()
    @property
    def value(s): return s._v
    @value.setter
    def value(s, x): s._v=float(int(round(x)))
    def str_for_value(s, x): return "%d" % int(round(x))
class Pan(object):
    def __init__(s): s.name="Pan"; s.min=-1.0; s.max=1.0; s.value=0.0; s.is_quantized=False; s.is_enabled=True
    canonical_parent=type("D",(),{"class_name":"X"})()
    def str_for_value(s, x): return "C" if abs(x)<1e-6 else ("%dR" % round(x*50) if x>0 else "%dL" % round(-x*50))
o=Oct(); P[1]=o; print("stepped? octave", u0._stepped(o), "| pan", u0._stepped(Pan()), "| volume-like 0..1", u0._stepped(P[2]))
u0._set_mode(10); tick(3)
for i in range(4): u0.receive_midi((0xB0,0x41,0x41)); tick(1)
print("turn V2 +4 clicks -> octave", o.value)
u0.receive_midi((0xB0,0x41,0x01)); tick(1); print("turn back 1 ->", o.value)
u0._toggle_flip(); tick(30); drain(); Clock.t+=5; tick(3)
for v in (10,30,50,70,100,120): u0.receive_midi((0xB0,0x01,v)); u0.receive_midi((0xB0,0x21,0)); tick(1)
print("flipped fader 2 swept up -> octave", o.value)
