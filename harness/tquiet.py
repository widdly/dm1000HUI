exec(open("harness/tbrowse.py").read().split("u0._set_mode(10); tick(3); drain()")[0])
u0._set_mode(10); tick(3); drain()
trk=SONG.visible_tracks[0]
Clock.t+=1; press(0x1C,7); tick(2); print("COMPARE ->", lcd2().split("\n")[0])
u0.receive_midi((0xB0,0x40,0x08)); tick(6)
trk.devices[1].__dict__['type']=2; trk.view.selected_device=trk.devices[1]   # Live hands over a new device
tick(3); print("device changed while browsing ->", lcd2().split("\n")[0])
press(0,5); tick(6); print("push (exit COMPARE) ->", lcd2().split("\n")[0], "| browsing", SH.browse is not None)
tick(20); print("2 s later ->", lcd2().split("\n")[0])
Clock.t+=1; press(0x1C,1); tick(2); u0.receive_midi((0xB0,0x40,0x48)); tick(2); press(0,5); tick(6); print("ASSIGN push ->", lcd2().split("\n")[0])
