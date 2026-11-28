exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
def rings():
    o=drain()["DM1000HUI"]; return [(b[1]-0x10,hex(b[2])) for b in o if b[0]==0xB0 and 0x10<=b[1]<=0x17]
u0._set_mode(-1); tick(5); t=u0._track(1); t.mixer_device.panning.value=-0.5; t.mixer_device.volume.value=0.85; tick(3); rings()
u0._toggle_flip(); tick(5); print("flip on (pan mode) -> rings sent", rings())
u0.receive_midi((0xB0,0x41,0x48)); tick(3); print("turn V-pot 2 (volume) -> volume", round(t.mixer_device.volume.value,3), "rings sent", rings())
Clock.t+=5; tick(3)
for v in (90,100,110): u0.receive_midi((0xB0,0x01,v)); u0.receive_midi((0xB0,0x21,0)); tick(1)
print("move fader 2 (pan) -> pan", round(t.mixer_device.panning.value,2), "rings", rings())
