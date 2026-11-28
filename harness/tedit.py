exec(open("harness/tclipkeys.py").read().rsplit("u0._set_mode(-1); tick(3); drain()", 1)[0])
import types as _t
log=[]
SONG.__dict__['delete_track']=lambda i: log.append(("delete_track",i)); SONG.__dict__['duplicate_track']=lambda i: log.append(("duplicate_track",i))
SONG.__dict__['delete_scene']=lambda i: log.append(("delete_scene",i)); SONG.__dict__['duplicate_scene']=lambda i: log.append(("duplicate_scene",i))
scenes=[_t.SimpleNamespace(name=n) for n in ("A","B","C")]; SONG.__dict__['scenes']=scenes; SONG.view.selected_scene=scenes[1]
u0._set_mode(-1); tick(3); drain()
def held(key, fn):
    k(*key); tick(1); fn(); k(*key, False); tick(2)
held((0x0C,2), lambda: press(2,1)); print("Delete + SEL 3 ->", log[-1], SH.overlay)
held((0x19,1), lambda: press(2,1)); print("Duplicate + SEL 3 ->", log[-1])
Clock.t+=1; held((0x0C,2), lambda: press(0x08,7)); print("Delete + DAW SAVE ->", log[-1])
# device delete via EFFECT
dev=SH.dev; trk0=SONG.visible_tracks[0]; dev.__dict__['canonical_parent']=trk0
trk0.__dict__['delete_device']=lambda i: log.append(("delete_device",i))
Clock.t+=1; held((0x0C,2), lambda: press(0x09,5)); print("Delete + EFFECT ->", log[-1], SH.overlay)
Clock.t+=1; held((0x19,1), lambda: press(0x09,5)); print("Duplicate + EFFECT ->", SH.overlay)
# clear automation: device mode, V-pot 2 press with Delete held
p=SH.dev_params[1]; p.__dict__['canonical_parent']=dev
pc=Clip(False); pc.__dict__['clear_envelope']=lambda q: log.append(("clear_envelope", q.name))
trk0.__dict__['playing_slot_index']=0; trk0.__dict__['clip_slots']=[Slot(pc)]
u0._set_mode(10); tick(2); held((0x0C,2), lambda: press(1,5)); print("device mode, Delete + V-pot 2 press ->", log[-1])
# frozen
trk0.__dict__['is_frozen']=True; v=p.value; u0.receive_midi((0xB0,0x41,0x48)); tick(1); print("frozen: turn V-pot 2 -> value unchanged", p.value==v, SH.overlay[0])
trk0.__dict__['is_frozen']=False
# fold: SEL held + its V-pot
t3=u0._track(3); t3.__dict__['is_foldable']=True; t3.__dict__['fold_state']=0
k(3,1); tick(1); u0.receive_midi((0xB0,0x43,0x08)); tick(1); print("SEL 4 held + V-pot 4 anticlockwise -> fold_state", t3.fold_state, SH.overlay[0])
u0.receive_midi((0xB0,0x43,0x48)); tick(1); k(3,1,False); tick(1); print("  clockwise -> fold_state", t3.fold_state)
# rack chains
class Chain(object): pass
rack=Dev("Rack",8); chains=[]
for n in ("Low","Mid","High"):
    ch=Chain(); ch.name=n; d=Dev(n+" EQ",8); d.__dict__['canonical_parent']=ch; ch.devices=[d]; ch.canonical_parent=rack; chains.append(ch)
rack.__dict__['chains']=chains; rack.__dict__['can_have_chains']=True; rack.__dict__['canonical_parent']=trk0
trk0.view.selected_device=chains[0].devices[0]; SONG.view.selected_track=trk0; tick(3)
k(0x08,5); Clock.t+=1; press(0x14,0); tick(2); k(0x08,5,False); print("OPTION + INC inside the rack ->", trk0.view.selected_device.name, SH.overlay)
