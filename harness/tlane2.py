# Envelope lanes: the desk assign list, DIRECT list, OPTION + fader, the 2x40 values, no pick-up.
exec(open("harness/tlocks.py").read().split("routing(3); tick(2)")[0])
res=Param(0.2, 0.0, 1.0); res.__dict__['name']="Resonance"; res.__dict__['canonical_parent']=dev
on=Param(1.0, 0.0, 1.0); on.__dict__['name']="Device On"; on.__dict__['canonical_parent']=dev
res.str_for_value=lambda v: "%d%%" % (v*100)
dev.parameters=[on, cut, res]; trk0.__dict__['devices']=[dev]
trk0.mixer_device.volume.__dict__['name']="Track Volume"; trk0.mixer_device.panning.__dict__['name']="Track Panning"
for i,p in enumerate([trk0.mixer_device.volume, trk0.mixer_device.panning]+trk0.mixer_device.sends): p.__dict__["canonical_parent"]=trk0.mixer_device; p.__dict__.setdefault("name", "Send %s" % "AB"[i-2] if i>1 else "")
trk0.mixer_device.__dict__['canonical_parent']=trk0
def fader(s, hi):
    u0.receive_midi((0xB0,s,hi)); u0.receive_midi((0xB0,0x20+s,0x00)); tick(3)
routing(4); print("ROUTING 4 (empty) ->", screen()[:2], "| SA", u0._name_cache.get(8))
vpot(9,1); tick(2); print("V-pot 10 turn (any V-pot) ->", screen()[:2])
vpot(9,-1); press(5,5); tick(2); print("back, push V-pot 6 (enter Auto Filter) ->", screen()[:2])
vpot(0,1); tick(2); print("turn ->", screen()[1])
press(0,5); tick(2); print("push on Frequency? ->", u0._lane_param(3) and u0._lane_param(3).name)
routing(4, hold=1.2); routing(4); L=lambda: u0._lane_lines()[1]
press(3,5); vpot(3,1); vpot(3,1); tick(2); print("again: enter Auto Filter, turn x2 ->", L())
vpot(3,-3); tick(2); print("to the top ->", L()); press(3,5); tick(2); print("push '..' -> back to", L())
press(3,5); vpot(3,2); press(3,5); tick(2); print("enter, turn to Resonance, push -> lane 4 =", u0._lane_param(3).name, "| SA", u0._name_cache.get(8), "| notes untouched", len(clip.notes))
envs[id(res)]=Env(res); Clock.t+=1.5; tick(2)
fader(1,0x60); Clock.t+=1; fader(4,0x20); Clock.t+=1
print("locks on Resonance", {k: round(v,2) for k,v in u0._lane_read(3)["locks"].items()})
key(0x19,5,True); fader(1,0x70); key(0x19,5,False); Clock.t+=1
print("OPTION + fader 2 up -> locks", {k: round(v,2) for k,v in u0._lane_read(3)["locks"].items()}, "|", SH.overlay[0])
key(0x19,5,True); fader(2,0x10); key(0x19,5,False); Clock.t+=1
print("OPTION + fader 3 (unlocked) down -> locks", {k: round(v,2) for k,v in u0._lane_read(3)["locks"].items()})
joy.receive_midi((0xBE,0,8)); joy.receive_midi((0xBE,1,8)); tick(2); print("DIRECT ->", SH.overlay, "| lane sel", SH.lane_sel)
routing(4); Clock.t+=5; tick(3); print("ENV 4 back on the faders, 2x40 ->", screen()[:2])
SH.lanes=[]; envs.clear(); envs[id(cut)]=Env(cut); SH.step_clip_seen=None; tick(3)
print("clip reopened with Frequency automated -> lanes", [p and p.name for p in u0._lanes()], "(no pick-up)")
routing(5); print("ROUTING 5 flashing ->", u0._lane_lines()[0])
SONG.view.selected_parameter=cut; tick(3); print("click Frequency in Live -> lane 5 =", u0._lane_param(4) and u0._lane_param(4).name, "| flashing", SH.lane_assign)
SONG.view.selected_parameter=res; tick(3); print("click Resonance with nothing flashing -> lanes", [p and p.name for p in u0._lanes()])
other=Param(0.5); other.__dict__['name']="Other"; other.__dict__['canonical_parent']=types.SimpleNamespace(canonical_parent=T[3], name="Dev", parameters=[])
routing(6); SONG.view.selected_parameter=other; tick(3); print("click another track's control ->", SH.overlay[0], "| still flashing", SH.lane_assign); routing(6)
Clock.t+=5; tick(3); print("ENV 5 on the faders, 2x40 ->", screen()[:2], "| SA", u0._name_cache.get(8))
Clock.t+=1.5; tick(2); u8.receive_midi((0xB0,1,0x50)); u8.receive_midi((0xB0,0x21,0)); tick(3); print("fader 10 -> group", SH.step_group, "| overlay", Clock.t < SH.overlay_until, "| 2x40", screen()[:2])
