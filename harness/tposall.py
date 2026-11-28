exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
for mode,name in ((-1,"pan"),(0,"send A"),(10,"device")):
    u0._set_mode(mode); SH.lcd_group=1; seen=set()
    for i in range(40):
        tick(1); o=drain()["DM1000HUI"]
        for b in o:
            if b[0]==0xF0 and b[6]==0x12 and b[7]==7: seen.add(bytes(b[8:-1]).decode())
    print(name, "-> bottom-right cell:", sorted(seen))
