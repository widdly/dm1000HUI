# Mock Live + _Framework, run the DM1000HUI script for N simulated seconds, count MIDI out.
import sys, types, random, importlib.util, collections, contextlib
SRC = sys.argv[1]                     # folder containing DM1000HUI/, DM1000HUI_2/, DM1000HUI_3/
SCEN = sys.argv[2] if len(sys.argv) > 2 else "idle"

class Clock: t = 1000.0
def _now(): return Clock.t
class Obs(object):
    def __init__(s): s.__dict__['_l'] = collections.defaultdict(list)
    def __getattr__(s, n):
        if n.startswith('add_') and n.endswith('_listener'):
            return lambda f, k=n[4:-9]: s._l[k].append(f)
        if n.startswith('remove_') and n.endswith('_listener'):
            return lambda f, k=n[7:-9]: s._l[k].remove(f)
        raise AttributeError(n)
    def __setattr__(s, n, v):
        old = s.__dict__.get(n, object()); s.__dict__[n] = v
        if old != v:
            for f in list(s._l.get(n, [])): f()
class Param(Obs):
    def __init__(s, v, lo=0.0, hi=1.0, d=None):
        Obs.__init__(s); s.min = lo; s.max = hi; s.value = v; s.default_value = d
    def str_for_value(s, x):
        import math
        return "-inf dB" if x <= 0 else "%.1f dB" % (40*math.log10(x/0.85) if x < 0.85 else (x-0.85)/0.15*6)
class Mixer(object):
    def __init__(s, sends): s.volume = Param(0.85, d=0.85); s.panning = Param(0.0, -1, 1, 0.0); s.sends = [Param(0.0) for _ in range(sends)]
class Track(Obs):
    def __init__(s, name, sends, arm=True):
        Obs.__init__(s); s.name = name; s.mute = False; s.solo = False; s.arm = False
        s.can_be_armed = arm; s.mixer_device = Mixer(sends); s.output_meter_left = 0.0
        s.output_meter_right = 0.0; s.is_part_of_selection = False
class View(Obs):
    def __init__(s, t): Obs.__init__(s); s.selected_track = t
class Song(Obs):
    def __init__(s):
        Obs.__init__(s)
        s.visible_tracks = [Track("Trk%d" % i, 2) for i in range(12)]
        s.tracks = s.visible_tracks
        s.return_tracks = [Track("Ret%d" % i, 2, False) for i in range(2)]
        s.master_track = Track("Master", 0, False)
        s.view = View(s.visible_tracks[0]); s.is_playing = False; s.record_mode = False; s.loop = False
        s.current_song_time = 0.0; s.last_event_time = 0.0
    def jump_by(s, b): pass
    def scrub_by(s, b): pass
    def start_playing(s): s.is_playing = True
    def stop_playing(s): s.is_playing = False
    def undo(s): pass
SONG = Song()

live = types.ModuleType('Live'); live.MidiMap = types.SimpleNamespace(forward_midi_cc=lambda *a: None, forward_midi_note=lambda *a: None)
sys.modules['Live'] = live
fw = types.ModuleType('_Framework'); cs = types.ModuleType('_Framework.ControlSurface')
class ControlSurface(object):
    def __init__(s, c): s._c_instance = c
    @contextlib.contextmanager
    def component_guard(s): yield
    def song(s): return SONG
    def log_message(s, m): pass
    def request_rebuild_midi_map(s): pass
    def update_display(s): pass
    def disconnect(s): pass
    def build_midi_map(s, h): pass
    def _send_midi(s, b, optimized=True): s._c_instance.out.append(tuple(b))
cs.ControlSurface = ControlSurface; sys.modules['_Framework'] = fw; sys.modules['_Framework.ControlSurface'] = cs
class CInst(object):
    def __init__(s): s.out = []
    def handle(s): return 0
    def set_session_highlight(s, *a): pass

insts = []
for folder in ("DM1000HUI", "DM1000HUI_2", "DM1000HUI_3"):
    pkg = types.ModuleType(folder); pkg.__path__ = [SRC + "/" + folder]; pkg.__package__ = folder
    sys.modules[folder] = pkg
    if folder == "DM1000HUI":                   # the one shared script module
        spec = importlib.util.spec_from_file_location("DM1000HUI.DM1000HUI", SRC + "/DM1000HUI/DM1000HUI.py")
        m = importlib.util.module_from_spec(spec); sys.modules["DM1000HUI.DM1000HUI"] = m; spec.loader.exec_module(m)
        m.time = types.SimpleNamespace(time=_now); m.DEBUG = False
        for _mn, _mod in list(sys.modules.items()):     # split script: every module's clock
            if _mn.startswith("DM1000HUI.") and hasattr(_mod, "time"):
                _mod.time = m.time
    exec(compile(open(SRC + "/" + folder + "/__init__.py").read(), folder + "/__init__.py", "exec"), pkg.__dict__)
    c = CInst(); insts.append((folder, pkg.create_instance(c), c))

def kind(b):
    s = b[0] & 0xF0
    if s == 0x90: return "ping"
    if s == 0xA0: return "meter"
    if s == 0xF0: return "sysex"
    if s == 0xB0:
        if b[1] in (0x0C, 0x2C): return "led"
        if b[1] < 8 or 0x20 <= b[1] < 0x28: return "fader"
        if 0x10 <= b[1] < 0x18: return "ring"
    return "other"
counts = collections.Counter()
def press(inst, zone, port):
    inst.receive_midi((0xB0, 0x0F, zone)); inst.receive_midi((0xB0, 0x2F, 0x40 | port))
    inst.receive_midi((0xB0, 0x0F, zone)); inst.receive_midi((0xB0, 0x2F, port))
random.seed(1)
SECONDS = 60
for tick in range(SECONDS * 10):
    Clock.t += 0.1
    if SCEN == "audio":
        for i, t in enumerate(SONG.visible_tracks[:6]):
            v = max(0.0, min(1.0, 0.6 + 0.2 * random.random() - 0.1 * (i % 3)))
            t.output_meter_left = v; t.output_meter_right = v * 0.95
    if SCEN == "busy":
        if tick == 100: press(insts[0][1], 0x0A, 3)            # bank right
        if tick == 150: press(insts[0][1], 0x0A, 1)            # bank left
        if tick == 200: press(insts[0][1], 2, 2)               # mute strip 3
        if tick == 250: press(insts[0][1], 0x0B, 7)            # V-pot mode: send A
        if tick == 300: press(insts[0][1], 0x0C, 3)            # flip
        if tick == 350: press(insts[0][1], 0x0C, 3)            # flip back
        if tick == 400: press(insts[1][1], 3, 1)               # select strip 12
        if tick == 450: SONG.start_playing()
    for name, inst, c in insts:
        inst.update_display()
        out = list(c.out); c.out = []
        for b in out:
            if b == (0x90, 0x00, 0x00): inst.receive_midi((0x90, 0x00, 0x7F))   # desk answers ping
        for b in out + c.out:
            counts[(name, "boot" if tick < 30 else "run", kind(b))] += 1
        c.out = []
tot = collections.Counter()
for (n, ph, k), v in sorted(counts.items()):
    tot[(n, ph)] += v
print("scenario %s, %ds simulated" % (SCEN, SECONDS))
for n in ("DM1000HUI", "DM1000HUI_2", "DM1000HUI_3"):
    run = {k: v for (nn, ph, k), v in counts.items() if nn == n and ph == "run"}
    print("  %-12s boot(3s) %5d msgs | after boot %5d msgs  %s" % (n, tot[(n, "boot")], tot[(n, "run")], dict(sorted(run.items()))))
