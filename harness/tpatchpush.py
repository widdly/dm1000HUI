exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import types as _t
t=u0._track(2)
types_=[_t.SimpleNamespace(display_name=n) for n in ("Ext. In","Resampling","1-Audio")]
chans=[_t.SimpleNamespace(display_name=n) for n in ("1/2","3/4","5/6")]
for tr in SONG.visible_tracks:
    tr.__dict__['available_input_routing_types']=types_; tr.__dict__['input_routing_type']=types_[0]
    tr.__dict__['available_input_routing_channels']=chans; tr.__dict__['input_routing_channel']=chans[0]
u0._set_mode(-1); tick(3)
Clock.t+=1; press(0x17,1); tick(2); print("AUTO PAN -> mode", SH.mode, "menu", SH.patch_menu)
u0.receive_midi((0xB0,0x42,0x41)); tick(2); print("turn V3 -> input", t.input_routing_type.display_name)
arm=t.arm; press(2,5); tick(2); print("push V3 -> menu", SH.patch_menu, "| mode", SH.mode, "| armed unchanged", t.arm==arm)
u0.receive_midi((0xB0,0x42,0x41)); tick(2); print("turn V3 -> channel", t.input_routing_channel.display_name)
press(2,5); tick(2); print("push V3 -> mode", SH.mode, "(back to pan -1)")
