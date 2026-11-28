exec(open("harness/tslots.py").read().split("st(\"start")[0])
routebtn(0); SONG.view.selected_track=t1; tick(3); routebtn(1); routebtn(0); drain()
for k in range(14):
    tick(1); o=drain()["DM1000HUI_3"]
    print(joy._tick, "active", SH.active_slot, "state", ["%d" % x if x is not None else "?" for x in joy._route_led_state], [("D" if b[2]==8 else str((0,4,1,5,2,6,3,7).index(b[2])+1))+("+" if b[1]==0 else "-") for b in o])
