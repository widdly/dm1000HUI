exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
press(0x0C,1); tick(3)                                        # leave the editor
empty=MClip([], 4.0); empty.name="Lead"; SONG.view.__dict__['detail_clip']=empty; tick(3)
press(0x0C,1); tick(3); press(0x0C,1); tick(5)                # clip mode, editor on an empty clip
print("empty clip -> name %r | notes %s | %s" % (empty.name, empty.notes, SH.overlay))
press(0x1B,0); tick(2)  # settings: key +1, scale -1, lock, grid +1, len +1
vpot(0,1); vpot(1,-1); vpot(2,1); vpot(4,1); vpot(5,1); tick(2)
press(0,5); tick(3)
print("after settings -> name %r" % empty.name, "| grid in clip", empty.view.grid_quantization, empty.view.grid_is_triplet)
SONG.view.__dict__['detail_clip']=clip; tick(5); print("other clip ->", SH.step_key, SH.step_scale, SH.step_lock, "| name", clip.name, "|", SH.overlay[1])
SONG.view.__dict__['detail_clip']=empty; tick(5); print("back -> stored", SH.step_key, SH.step_scale, SH.step_grid, SH.step_lock, SH.step_deflen, "|", SH.overlay)
empty.name="My Lead [C#|Mel Min|1/8T|L|1]"; SONG.view.__dict__['detail_clip']=clip; tick(3); SONG.view.__dict__['detail_clip']=empty; tick(5)
print("renamed by hand, tag kept ->", SH.step_key, SH.step_scale, SH.step_grid, SH.step_lock, SH.step_deflen, "|", SH.overlay[0])
