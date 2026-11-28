import sys, types
sys.argv=["sim.py", sys.argv[1] if len(sys.argv) > 1 else "dm1000", "none"]
src=open("harness/sim.py").read().split("insts = []")[0]
exec(src)
# --- fake devices ---
class DParam(Param):
    def __init__(s, name, v=0.5, lo=0.0, hi=1.0, q=False):
        Param.__init__(s, v, lo, hi); s.__dict__['name']=name; s.__dict__['is_quantized']=q; s.__dict__['is_enabled']=True
    def str_for_value(s, x): return "%s=%.2f" % (s.name[:3], x)
class Dev(Obs):
    def __init__(s, name, n):
        Obs.__init__(s); s.name=name
        s.parameters=[DParam("Device On",1,0,1,True)]+[DParam("Param %d"%i, 0.5) for i in range(1,n+1)]
        s.parameters[3]=DParam("Pan Amount",0.0,-1.0,1.0)
        s.parameters[5]=DParam("Mode",0,0,3,True)
class TView(Obs):
    def __init__(s): Obs.__init__(s); s.selected_device=None
for t in SONG.visible_tracks: t.__dict__['view']=TView(); t.__dict__['devices']=[]
trk=SONG.visible_tracks[0]; trk.devices=[Dev("Reverb",20), Dev("EQ Eight",6)]; trk.view.selected_device=trk.devices[0]
SONG.__dict__['appointed_device']=None
SONG.view.__dict__['select_device']=lambda d: setattr(SONG.view.selected_track.view,'selected_device',d)
dc=types.ModuleType('_Framework.DeviceComponent')
class DeviceComponent(object):
    def set_device(s,d): s.d=d
dc.DeviceComponent=DeviceComponent; sys.modules['_Framework.DeviceComponent']=dc
ControlSurface.set_device_component=lambda s,c: None
exec("insts = []"+open("harness/sim.py").read().split("insts = []")[1].split("def kind(b)")[0])
def tick(n=1):
    for _ in range(n):
        Clock.t += 0.1
        for nm,i,c in insts:
            i.update_display()
            if (0x90,0,0) in c.out: i.receive_midi((0x90,0,0x7F))
def drain():
    r={nm:list(c.out) for nm,i,c in insts}
    for nm,i,c in insts: c.out=[]
    return r
lcd={}
def show(label):
    o=drain()
    for b in o["DM1000HUI"]:
        if b[0]==0xF0 and b[6]==0x12: lcd[b[7]]=bytes(b[8:-1]).decode()
    sa=[bytes(b[8:-1]).decode() for b in o["DM1000HUI"] if b[0]==0xF0 and b[6]==0x10 and b[7]==8]
    names1=[bytes(b[8:-1]).decode() for b in o["DM1000HUI"] if b[0]==0xF0 and b[6]==0x10 and b[7]<8]
    names2=[bytes(b[8:-1]).decode() for b in o["DM1000HUI_2"] if b[0]==0xF0 and b[6]==0x10 and b[7]<8]
    print("== %s" % label)
    print("   LCD |%s|" % "".join(lcd.get(k," "*10) for k in range(4)))
    print("       |%s|" % "".join(lcd.get(k," "*10) for k in range(4,8)))
    if sa: print("   SELECT ASSIGN:", sa[-1])
    if names1 or names2: print("   strips 1-8:", names1, " 9-16:", names2)
    return o
u0=insts[0][1]; u8=insts[1][1]
def press(inst,z,p):
    inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,0x40|p)); inst.receive_midi((0xB0,0x0F,z)); inst.receive_midi((0xB0,0x2F,p))
tick(30); show("startup (pan mode)")
print("   blue hand appointed:", SONG.appointed_device.name)
tick(20); show("after overlay time")
OPT=lambda f: (setattr(sys.modules["dm1000hui_shared"],"option",True), f(), setattr(sys.modules["dm1000hui_shared"],"option",False))
Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); tick(1); o=show("F1 -> device mode")
print("   F1 LED:", [b for b in o["DM1000HUI"] if b[1] in (0x0C,0x2C)][-2:])
tick(20); show("overlay gone")
p6=trk.devices[0].parameters[6]; v0=p6.value
u8.receive_midi((0xB0,0x40+0,0x45)); tick(2); show("V-pot 9 turned +5 (param 9 group)")
u0.receive_midi((0xB0,0x40+5,0x41)); tick(2); show("V-pot 6 turned +1 -> group params 5-8")
print("   param 6 value %.3f -> %.3f" % (v0, p6.value))
u0.receive_midi((0xB0,0x49,0x43)); tick(2); show("LCD knob 2 +3 (param 6)")
q=trk.devices[0].parameters[5]; u0.receive_midi((0xB0,0x48,0x41)); tick(2); print("   'Mode' (quantized) now", q.value)
Clock.t+=1; u0.receive_midi((0xB0,0x4C,0x54)); tick(2); show("Tab right -> params 9-12")
u0.receive_midi((0xB0,0x4C,0x54)); u0.receive_midi((0xB0,0x4C,0x54)); tick(2); show("Tab right x2 -> 17-20 (page 2)")
tick(20); show("page 2 settled")
Clock.t+=1; press(u0,0x09,5); tick(3); show("[EFFECT] -> next device")
print("   blue hand appointed:", SONG.appointed_device.name)
Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); tick(25); show("F1 again -> back to pan")
press(u0,0x0B,7); tick(2); show("AUX 1 (send A)")
Clock.t+=1; OPT(lambda: press(u0,0x1B,0)); tick(30); drain()
tick(100); o=drain(); print("device mode idle 10 s: port1 %d msgs, port2 %d msgs (pings: %d)" % (len(o["DM1000HUI"]), len(o["DM1000HUI_2"]), sum(1 for b in o["DM1000HUI"] if b[0]==0x90)))
trk.devices[1].parameters[2].value=0.9; tick(3); o=drain(); print("one param changed in Live ->", [b for b in o["DM1000HUI"] if b[0]!=0x90])
