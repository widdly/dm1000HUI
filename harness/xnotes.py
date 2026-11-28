# Exec'd by tstep.py and tmidiclip.py (not a test): Live 12's note API for the mock MIDI clips.
# get_notes_extended / remove_notes_extended are keyword-only (src liveapi.py always passes keywords)
# and return note objects with float velocity, as Live does. Stored rows stay
# [pitch, time, duration, velocity, mute] (velocity an int when whole) so the tests can print them,
# with a 6th field, probability, only when it isn't 1.0.
import sys, types as _xt


class XNote(object):
    # Live.Clip.MidiNoteSpecification, and the MidiNote that the get calls return.
    def __init__(s, pitch, start_time, duration, velocity=100.0, mute=False, probability=1.0, note_id=None):
        s.pitch = int(pitch); s.start_time = float(start_time); s.duration = float(duration)
        s.velocity = float(velocity); s.mute = bool(mute); s.probability = float(probability); s.note_id = note_id


def _x_in(r, from_time, from_pitch, time_span, pitch_span):
    return from_time <= r[1] < from_time + time_span and from_pitch <= r[0] < from_pitch + pitch_span


def _x_note(r):
    return XNote(*r[:6], note_id=id(r))


def x_patch(obj, get, put):
    # Give obj (a mock clip instance) the note API over get() -> rows / put(rows).
    def get_notes_extended(*, from_time, from_pitch, time_span, pitch_span):
        return tuple(_x_note(r) for r in get() if _x_in(r, from_time, from_pitch, time_span, pitch_span))
    def remove_notes_extended(*, from_time, from_pitch, time_span, pitch_span):
        put([r for r in get() if not _x_in(r, from_time, from_pitch, time_span, pitch_span)])
    def add_new_notes(specs):
        rows = []
        for n in specs:
            assert isinstance(n, XNote), "add_new_notes wants MidiNoteSpecification, got %r" % (n,)
            v = n.velocity
            rows.append([n.pitch, n.start_time, n.duration, int(v) if v == int(v) else v, n.mute] +
                        ([round(n.probability, 3)] if n.probability != 1.0 else []))
        put(list(get()) + rows)
    def get_all_notes_extended():
        return tuple(_x_note(r) for r in get())
    def remove_notes_by_id(ids):
        ids = set(ids)
        put([r for r in get() if id(r) not in ids])
    for f in (get_notes_extended, remove_notes_extended, add_new_notes, get_all_notes_extended,
              remove_notes_by_id):
        obj.__dict__[f.__name__] = f


_L = sys.modules['Live']
if not hasattr(_L, "Clip"):
    _L.Clip = _xt.SimpleNamespace()
_L.Clip.MidiNoteSpecification = XNote
