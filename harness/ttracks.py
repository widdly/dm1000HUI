exec(open("harness/tstep.py").read().split("n0=len(clip.notes)")[0])
class Slot(object):
    def __init__(s, clip=None): s.clip=clip
    @property
    def has_clip(s): return s.clip is not None
    def create_clip(s, length): s.clip=MClip([], length); s.clip.name="New"
    def fire(s): s.fired=True
T=SONG.visible_tracks
def setup(t, midi, clips, fold=False):
    t.__dict__['has_midi_input']=midi; t.__dict__['is_foldable']=fold
    t.__dict__['clip_slots']=[Slot(c) for c in clips]
c2=MClip([(48,0.0,0.25,100,False)], 4.0); c2.name="Bass B"
aud=types.SimpleNamespace(name="Loop", is_midi_clip=False, is_audio_clip=True)
setup(T[0], True, [None, clip, None])
setup(T[1], False, [None, aud, None])          # audio track
setup(T[2], False, [None, None, None], True)   # group track
setup(T[3], True, [None, c2, None])
setup(T[4], True, [None, None, None])          # MIDI track, empty slot
SONG.__dict__['signature_numerator']=4; SONG.__dict__['signature_denominator']=4
SONG.__dict__['scenes']=[types.SimpleNamespace(name=n) for n in ("Intro","Verse","Chorus")]
SONG.view.selected_track=T[0]; SONG.view.__dict__['highlighted_clip_slot']=T[0].clip_slots[1]; tick(5)
def where(): return "%s slot %d" % (SONG.view.selected_track.name, SONG.view.selected_track.clip_slots.index(SONG.view.highlighted_clip_slot)+1)
def show(lab): tick(3); t,b,s=screen(); print("%-22s %-14s|%s|\n%-37s|%s|" % (lab, where(), t, "", b))
show("start")
press(0x0A,2); show("CHANNEL + (skips audio, group)")
press(0x0A,2); show("CHANNEL + (empty slot)")
press(0x0A,2); show("CHANNEL + at the end")
press(0x0A,3); show("BANK + (ignored)")
press(0x1C,0); show("INSERT on the empty slot")
press(0,5); show("push -> new clip, playing")
print("   new clip:", T[4].clip_slots[1].clip.name if T[4].clip_slots[1].has_clip else None, "| fired", getattr(T[4].clip_slots[1], "fired", False), "| mode", SH.mode)
press(0x0A,0); press(0x0A,0); show("CHANNEL - x2")
