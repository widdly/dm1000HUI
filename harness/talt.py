import sys
src=open("harness/tdev.py").read()
exec(src.split("lcd={}")[0])
u0=insts[0][1]; m=sys.modules['DM1000HUI.DM1000HUI']
tick(60); drain()
SONG.view.selected_track=trk; trk.devices.append(Dev("Delay",8)); trk.view.selected_device=trk.devices[0]; tick(3)
def key(z,p,d=True): u0.receive_midi((0xB0,0x0F,z)); u0.receive_midi((0xB0,0x2F,(0x40 if d else 0)|p))
def tap(k): Clock.t+=1; key(*k); key(k[0],k[1],False); tick(3)
key(0x08,4); tap(m.INC_KEY); key(0x08,4,False); print("ALT+INC ->", trk.view.selected_device.name)
key(0x08,4); tap(m.DEC_KEY); key(0x08,4,False); print("ALT+DEC ->", trk.view.selected_device.name)
tap(m.INC_KEY); print("plain INC ->", trk.view.selected_device.name)
key(0x08,0); tap(m.INC_KEY); key(0x08,0,False); print("old CTRL key + INC (plain step) ->", trk.view.selected_device.name)
