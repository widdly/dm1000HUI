exec(open("harness/tclipkeys.py").read().rsplit("u0._set_mode(-1); tick(3); drain()", 1)[0])
import types as _t
c2=Clip(True); c2.name="Bass Fill"; c4=Clip(False); c4.name="Chords B"
for c in (c2,c4): c.__dict__['is_playing']=False; c.__dict__['is_triggered']=False; c.__dict__['color_index']=1
slots[:]=[Slot(aclip), Slot(c2), Slot(), Slot(c4)]; trk.__dict__['clip_slots']=slots
scenes=[_t.SimpleNamespace(name=n) for n in ("Intro","Verse","","Chorus")]; SONG.__dict__['scenes']=scenes
V=SONG.view
class VW(object):            # like Live: choosing a scene moves the selected slot on the selected track
    def __getattr__(s, k): return getattr(V, k)
    def __setattr__(s, k, v):
        setattr(V, k, v)
        if k == "selected_scene": setattr(V, "highlighted_clip_slot", slots[scenes.index(v)])
SONG.__dict__['view']=VW(); V.highlighted_clip_slot=slots[0]; V.detail_clip=aclip
u0._set_mode(-1); tick(3); drain()
Clock.t+=1; press(0x0C,1); tick(30)
def where(): s=V.highlighted_clip_slot; return "slot %d" % (slots.index(s)+1)
for lab,key,ctrl in (("INC",(0x14,0),False),("INC",(0x14,0),False),("INC",(0x14,0),False),("INC",(0x14,0),False),("DEC",(0x1B,7),False),("CTRL+DEC",(0x1B,7),True)):
    if ctrl: k(0x08,4)
    Clock.t+=1; press(*key); tick(4)
    if ctrl: k(0x08,4,False)
    print(lab, "->", where(), "| detail", V.detail_clip.name, "|", lcdl()[:42], "|", SH.overlay and SH.overlay[0])
