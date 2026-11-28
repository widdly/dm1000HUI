exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import types as _t
t=u0._track(1)
for nm, src in (("1 Analog Synth Lead Vocals", "Ext. In"), ("Drums", "3-Audio Bus Long Group Name"), ("Lead Vocal Double Take 2", "Resampling"), ("Bass", "A very long routing source name for test")):
    t.__dict__['name']=nm
    u0._routing=lambda tr, kind, channel=False, src=src: ([], _t.SimpleNamespace(display_name=("1/2" if channel else src)))
    SH.patch_last=t; SH.mode=20; SH.patch_menu=0
    l1,l2=u0._patch_lines(); print(len(l1), "|%s|" % l1)
