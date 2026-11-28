exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import Live as L, types as _t
class BI(object):
    def __init__(s, name, children=(), loadable=False, device=False, folder=None, selected=False):
        s.name=name; s.children=list(children); s.is_loadable=loadable; s.is_device=device
        s.is_folder=bool(children) and not device if folder is None else folder; s.is_selected=selected
presets=[BI("Small Hall",loadable=True),BI("Big Hall",loadable=True,selected=True),BI("Plate",loadable=True)]
reverb=BI("Reverb",children=[BI("Halls",children=presets,selected=True),BI("Rooms",children=[BI("Booth",loadable=True)])],loadable=True,device=True,selected=True)
ae=BI("Audio Effects",children=[BI("Chorus",loadable=True,device=True),reverb],selected=True)
loaded=[]
class Br(object):
    audio_effects=ae; instruments=BI("Instruments",children=[BI("Operator",loadable=True,device=True)]); midi_effects=BI("MIDI Effects")
    sounds=BI("Sounds"); drums=BI("Drums"); max_for_live=BI("Max for Live"); plugins=BI("Plug-ins"); packs=BI("Packs")
    user_library=BI("User Library"); current_project=BI("Current Project"); user_folders=[]; colors=[]
    hotswap_target=None
    def load_item(s,i): loaded.append((i.name, s.hotswap_target, getattr(SONG.view.selected_track.view,'device_insert_mode',None)))
    def relation_to_hotswap_target(s,i): return 0
br=Br()
vis={}
class AV:
    def show_view(s,n): vis[n]=True
    def is_view_visible(s,n): return vis.get(n,False)
L.Application=_t.SimpleNamespace(get_application=lambda: type("A",(),{"view":AV(),"browser":br})())
L.Browser=_t.SimpleNamespace(Relation=_t.SimpleNamespace(equal=1))
L.Device=_t.SimpleNamespace(DeviceType=_t.SimpleNamespace(instrument=1,audio_effect=2,midi_effect=4))
L.Track=_t.SimpleNamespace(DeviceInsertMode=_t.SimpleNamespace(default=0,selected_right=2))
SH.dev.__dict__['type']=2
for t in SONG.visible_tracks: t.view.__dict__['device_insert_mode']=0
def lcd2():
    tick(2); o=drain()["DM1000HUI"]
    for b in o:
        if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
    sa=[bytes(b[8:-1]).decode() for b in o if b[0]==0xF0 and b[6]==0x10 and b[7]==8]
    leds=[(b[2]&0x0F, "on" if b[2]&0x40 else "off") for j,b in enumerate(o) if b[1]==0x2C and j and o[j-1][2]==0x1C]
    return "|%s|\n   |%s| SA=%s leds=%s" % ("".join(lcd.get(i," "*10) for i in range(4)),"".join(lcd.get(i," "*10) for i in range(4,8)), sa[-1] if sa else "-", leds)
u0._set_mode(10); tick(3); drain()
Clock.t+=1; k(0x09,5); tick(12); print("hold EFFECT 1 s ->", lcd2(), "| target", br.hotswap_target is SH.dev)
u0.receive_midi((0xB0,0x40,0x48)); print("turn V-pot 1 ->", lcd2())
u0.receive_midi((0xB0,0x4C,0x00)); print("Tab left (up) ->", lcd2())
u0.receive_midi((0xB0,0x4C,0x00)); print("Tab left again ->", lcd2())
press(0,5); print("push V-pot (open Audio Effects) ->", lcd2())
u0.receive_midi((0xB0,0x40,0x48)); press(0,5); print("turn + push (open Reverb) ->", lcd2())
arm=[t.arm for t in SONG.visible_tracks]
u0.receive_midi((0xB0,0x40,0x48)); press(0,5); press(0,5); print("open Halls, push loads ->", loaded[-1][:1], "| arms unchanged", arm==[t.arm for t in SONG.visible_tracks])
print("   ", lcd2())
k(0x09,5,False); Clock.t+=1; press(0x09,5); print("EFFECT short -> browse", SH.browse, "target", br.hotswap_target, lcd2())
Clock.t+=1; press(0x1C,0); print("INSERT ->", lcd2())
press(0,5); u0.receive_midi((0xB0,0x40,0x48)); press(0,5); print("Audio Effects > Reverb (device folder) ->", lcd2())
press(0,5); print("push loads default Reverb, inserted ->", loaded[-1][0], "insert mode during load", loaded[-1][2], "| browse", SH.browse)
print("   track insert mode now", SONG.view.selected_track.view.device_insert_mode)
Clock.t+=1; press(0x1C,1); print("ASSIGN -> browse kind", SH.browse and SH.browse["kind"]); Clock.t+=1; press(0x0B,2); print("PAN -> browse", SH.browse, "mode", SH.mode)
