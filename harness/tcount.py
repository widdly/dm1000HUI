exec(open("harness/tdev.py").read().split("tick(30); show(\"startup (pan mode)\")")[0])
class BT(object):
    def __init__(s,b,be,su,t=0): s.bars,s.beats,s.sub_division,s.ticks=b,be,su,t
pos=[1,1,1]
SONG.__dict__['get_current_beats_song_time']=lambda: BT(*pos)
def render(d):
    out=""
    for c in d:
        out += " " if c==0x20 else str(c&0x0F)+("." if c&0x10 else "")
    return out
def run(label, n=1):
    tick(n); o=drain()["DM1000HUI"]
    cs=[b for b in o if b[0]==0xF0 and b[6]==0x11]
    leds=[(b[2]&0x0F,b[2]>>6) for b in o if b[1]==0x2C] 
    print("%-22s msgs %s  display [%s]" % (label, [" ".join("%02X"%x for x in b[7:-1]) for b in cs], render(insts[0][1]._counter_last)))
tick(25); o=drain()["DM1000HUI"]
print("counter LEDs:", [b for b in o if b[1]==0x0C and b[2]==0x16][:1], [hex(b[2]) for i,b in enumerate(o) if b[1]==0x2C and o[i-1][2]==0x16])
print("first full send:", [" ".join("%02X"%x for x in b[7:-1]) for b in o if b[0]==0xF0 and b[6]==0x11])
pos[:]=[1,1,2]; run("sixteenth 1->2")
pos[:]=[1,2,1]; run("beat 1->2")
pos[:]=[12,3,4]; run("bar 1->12")
run("no change")
pos[:]=[123,4,4]; run("bar 123")
