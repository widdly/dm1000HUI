exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import json
store={}
SONG.__dict__['get_data']=lambda k, d=None: store.get(k, d)
SONG.__dict__['set_data']=lambda k, v: store.__setitem__(k, v)
if not hasattr(SONG,'master_track'): SONG.__dict__['master_track']=SONG.visible_tracks[-1]
for t in SONG.visible_tracks:
    for d in t.devices:
        d.__dict__['canonical_parent']=t
        for q in d.parameters: q.__dict__['canonical_parent']=d
trk=SONG.visible_tracks[0]; rev, eq = trk.devices
print("tracks:", [t.name for t in SONG.tracks][:3], "| devices on", trk.name, [d.name for d in trk.devices])
# make some state
SH.slots[2]=eq
SH.custom[0]=rev.parameters[3]; SH.custom[16+5]=eq.parameters[2]; SH.cust_bank=1
SH.joy_map=[(rev, rev.parameters[1], rev.parameters[2])]; SH.joy_on=False; SH.clip_grid=6
tick(25); print("stored:", sorted(store), "|", len(store.get("dm1000hui_state","")), "chars")
d=json.loads(store["dm1000hui_state"]); print("  slot 3 ->", d["slots"][2], "| custom 1 ->", d["custom"][0])
# fresh start (Live restarted with this Set)
SH.slots=[None]*8; SH.custom=[None]*128; SH.joy_map=[]; SH.cust_bank=0; SH.clip_grid=4
u0._state_load()
print("reloaded: slot 3", SH.slots[2] is eq, "| custom b1 V1", SH.custom[0] is rev.parameters[3], "| b2 V6", SH.custom[21] is eq.parameters[2],
      "| bank", SH.cust_bank+1, "| joy", SH.joy_map and SH.joy_map[0][1].name, "on", SH.joy_on, "| grid", SH.clip_grid)
# device moved: swap order on the track, names still unique
trk.devices=[eq, rev]; u0._state_load(); print("devices reordered -> slot 3 still EQ:", SH.slots[2] is eq, "| custom 1 still Reverb param:", SH.custom[0] is rev.parameters[3])
# different Set opened (no saved data) -> cleared
store.clear(); store["dm1000hui_set_id"]="other"; tick(25); print("other Set opened -> slots", [x for x in SH.slots if x], "custom", [x for x in SH.custom if x])
nothing_written = "dm1000hui_state" not in store; print("  nothing written to it yet:", nothing_written)
# a device inside a rack chain
class Chain(object): pass
store.clear(); tick(25)
rack=Dev("Audio Effect Rack",8); ch=Chain(); inner=Dev("Delay",6)
ch.devices=[inner]; ch.canonical_parent=rack; rack.__dict__['chains']=[ch]; rack.__dict__['canonical_parent']=trk
inner.__dict__['canonical_parent']=ch
for q in inner.parameters: q.__dict__['canonical_parent']=inner
trk.devices=[eq, rev, rack]
SH.slots[0]=inner; SH.custom[3]=inner.parameters[4]; tick(25)
d=json.loads(store["dm1000hui_state"]); print("rack: slot 1 ref", d["slots"][0])
SH.slots=[None]*8; SH.custom=[None]*128; u0._state_load(); print("rack reloaded: slot 1", SH.slots[0] is inner, "| custom V4", SH.custom[3] is inner.parameters[4])
