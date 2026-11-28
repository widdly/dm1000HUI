exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
clip.is_playing=True
for pos,lab in ((0.05,"step 1 A2 v100"),(0.3,"step 2 empty"),(0.55,"step 3 C3 v90"),(1.3,"step 6 chord v70")):
    clip.playing_position=pos; drain(); tick(3)
    m=[b for b in drain()["DM1000HUI"] if b[0]==0xA0]
    tick(1); lv={(b[1]): b[2]&0x0F for b in m}
    print("%-18s meters %s" % (lab, {k:v for k,v in sorted(u0._meter_cache.items()) if v}))
clip.notes.append([70,1.75,0.25,5,False]); SH.step_cache=None; clip.playing_position=1.8; tick(3)
print("%-18s meters %s" % ("step 8 v5 (quiet)", {k:v for k,v in sorted(u0._meter_cache.items()) if v}))
