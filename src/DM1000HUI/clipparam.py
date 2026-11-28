# Clip settings and MIDI note tools, shaped like device parameters so clip mode can use the
# same V-pot / fader / display code as device mode.
import math
import time
import Live
from .settings import *
from .liveapi import notes_get, notes_remove, notes_add, notes_all, notes_replace_all
from .shared import _SHARED, _flag, _set_flag

def _length_steps(length, clicks, bar):
    # Loop length one musical step per click: whole bars from 1 bar up; below a bar it halves
    # (1/2, 1/4, 1/8, 1/16 of a 4/4 bar: 2, 1, 0.5, 0.25 beats). Odd lengths snap to the next
    # step in the direction turned.
    ladder = [x for x in (0.25, 0.5, 1.0, 2.0) if x < bar - 1e-9]
    for _ in range(abs(clicks)):
        if clicks > 0:
            if length < bar - 1e-9:
                bigger = [x for x in ladder if x > length + 1e-9]
                length = bigger[0] if bigger else bar
            else:
                length = (int(length / bar + 1e-9) + 1) * bar
        else:
            if length > bar + 1e-9:
                length = max(bar, (int(-(-length // bar) + 1e-9) - 1) * bar if abs(length / bar - round(length / bar)) < 1e-9
                             else int(length / bar) * bar)
            else:
                smaller = [x for x in ladder if x < length - 1e-9]
                length = smaller[-1] if smaller else (ladder[0] if ladder else length)
    return length


def _bar_beats(clip):
    try:
        return 4.0 * clip.signature_numerator / clip.signature_denominator
    except Exception:
        return 4.0


def _bbs(clip, t, length=False):
    # Beat time as bars.beats.sixteenths (positions count from 1, lengths from 0), as Push shows them.
    try:
        num, den = clip.signature_numerator, clip.signature_denominator
    except Exception:
        num, den = 4, 4
    per_bar = 4.0 * num / den
    per_beat = den / 4.0
    off = 0 if length else 1
    if not length and t < 0:
        return "%.2f" % t
    return "%d.%d.%d" % (int(t / per_bar) + off, int(t % per_bar * per_beat) + off,
                         int(t % (1.0 / per_beat) * 4.0) + off)




def _note_name(p):
    return "%s%d" % (NOTE_NAMES[int(p) % 12], int(p) // 12 - 2)       # Live: 60 = C3


def _get_notes(c):
    # All of a MIDI clip's notes: (pitch, time, duration, velocity, mute)
    try:
        return notes_all(c)
    except Exception:
        return []


def _put_notes(c, notes):
    notes_replace_all(c, notes)


def _offbeat(t):
    # Is this note on the second 16th of an 8th (where swing moves it)? Its offset from there.
    r = t % 0.5
    return (0.125 <= r < 0.5), r - 0.25


def _note_measure(k, c):
    # Ring position (0..1) and 40x2 text for a note tool, from the notes as they are now.
    notes = _get_notes(c)
    if not notes:
        return 0.0, "no notes"
    pitches = [n[0] for n in notes]
    vels = [n[3] for n in notes]
    if k == "ntrans":
        lo, hi = min(pitches), max(pitches)
        return (lo + hi) / 254.0, (_note_name(lo) if lo == hi else "%s-%s" % (_note_name(lo), _note_name(hi)))
    if k == "nvel":
        avg = sum(vels) / float(len(vels))
        return avg / 127.0, "avg %d" % int(round(avg))
    if k == "dyn":
        return (max(vels) - min(vels)) / 126.0, "%d-%d" % (int(min(vels)), int(max(vels)))
    if k == "nlen":
        avg = sum(n[2] for n in notes) / float(len(notes))
        return min(1.0, avg / 1.0), "%.2g/16" % (avg * 4)
    if k == "swing":
        offs = [o for ok, o in (_offbeat(n[1]) for n in notes) if ok]
        sw = sum(offs) / len(offs) / 0.25 * 100 if offs else 0.0
        return 0.5 + sw / 100.0, "%+d %%" % int(round(sw))
    if k == "nudge":
        offs = [n[1] - round(n[1] * 4) / 4.0 for n in notes]
        avg = sum(offs) / len(offs) * 16           # in 64th notes (1/16 beat), the nudge step
        return 0.5 + avg / 8.0, "%+.1f/64" % avg
    return 0.0, ""


def _note_step(k, c, clicks, fine):
    notes = _get_notes(c)
    if not notes:
        return
    if k == "ntrans":                                 # every note a semitone per click
        lo, hi = min(n[0] for n in notes), max(n[0] for n in notes)
        d = max(-lo, min(127 - hi, clicks))
        for n in notes:
            n[0] += d
    elif k == "nvel":                                 # every velocity 5 per click (fine: 1)
        for n in notes:
            n[3] = max(1, min(127, n[3] + clicks * (1 if fine else 5)))
    elif k == "dyn":                                  # spread / squeeze velocities around their average
        avg = sum(n[3] for n in notes) / float(len(notes))
        f = max(0.0, 1.0 + clicks * (0.025 if fine else 0.1))
        for n in notes:
            n[3] = max(1, min(127, int(round(avg + (n[3] - avg) * f))))
    elif k == "nlen":                                 # every length 10 % per click (fine: 2.5 %)
        f = (1.025 if fine else 1.1) ** clicks
        end = c.loop_end if c.looping else c.end_marker
        for n in notes:
            nxt = [m[1] for m in notes if m[0] == n[0] and m[1] > n[1]]
            limit = min([end] + nxt) - n[1]
            n[2] = max(1.0 / 64, min(limit, n[2] * f)) if limit > 0 else n[2]
    elif k == "swing":                                # off-beat 16ths later / earlier, 5 % per click
        step = clicks * 0.25 * (0.01 if fine else 0.05)
        for n in notes:
            ok, off = _offbeat(n[1])
            if ok:
                n[1] += max(-0.1125, min(0.1125, off + step)) - off
    elif k == "nudge":                                # all notes a 1/64 note per click (fine: 1/256)
        d = clicks * (1.0 / 64 if fine else 1.0 / 16)
        first = min(n[1] for n in notes)
        d = max(-first, d)
        for n in notes:
            n[1] += d
    _put_notes(c, notes)


class ClipParam(object):
    # One clip setting, shaped like a device parameter (name, value, min, max, is_quantized,
    # default_value, str_for_value) so rings, flip, the display knobs and defaults work as for
    # devices. push() is the V-pot / ENTER press: switches toggle, actions run, values reset.
    def __init__(self, key, name, short):
        self.key, self.name, self.short = key, name, short

    def _clip(self):
        try:
            clip = _SHARED.song.view.detail_clip
            clip.name
            return clip
        except Exception:
            return None

    # -- availability --
    @property
    def is_enabled(self):
        c = self._clip()
        if c is None:
            return False
        audio = getattr(c, "is_audio_clip", False)
        k = self.key
        if k in ("gain", "transpose", "detune", "warp"):
            return audio
        if k == "empty":
            return False                        # a free place in the layout
        if k == "end":
            return not c.looping                # Live ignores the End marker while the clip loops
        if k in NOTE_KEYS or k == "strength":
            return getattr(c, "is_midi_clip", False)
        if k == "ram":
            return getattr(c, "is_audio_clip", False)
        if k in ("launch", "dupclip"):
            return not getattr(c, "is_arrangement_clip", False)
        if k in ("position", "length") and audio and not c.warping:
            return False
        if k in ("quantize", "duplicate"):
            return getattr(c, "is_midi_clip", False)
        return True

    @property
    def is_quantized(self):
        return self.key not in ("gain", "position", "length", "start", "end", "strength") + NOTE_KEYS

    # -- range --
    @property
    def min(self):
        c = self._clip()
        k = self.key
        if k == "transpose":
            return -48.0
        if k == "detune":
            return -50.0
        if k == "position" and c is not None:
            return min(0.0, c.loop_start)
        if k == "start" and c is not None:
            return min(0.0, c.start_marker)
        if k == "end" and c is not None:
            return c.start_marker + 0.25
        if k == "strength":
            return 0.1
        if k == "length" and c is not None:
            return min(0.25, c.loop_end - c.loop_start)
        return 0.0

    @property
    def max(self):
        c = self._clip()
        k = self.key
        if k in ("gain", "loop", "active", "duplicate", "crop", "empty", "launch", "clear", "ram", "dupclip",
                 "strength") + NOTE_KEYS:
            return 1.0
        if k == "transpose":
            return 48.0
        if k == "detune":
            return 49.0
        if k == "warp":
            return float(len(self._warp_modes(c)))
        if k == "colour":
            return float(CLIP_COLOURS - 1)
        if k == "quantize":
            return float(len(QUANT_GRIDS) - 1)
        if c is None:
            return 1.0
        bar = _bar_beats(c)
        if k == "position":
            return max(64 * bar, c.loop_start + 16 * bar)
        if k == "length":
            return max(64 * bar, (c.loop_end - c.loop_start) + 16 * bar)
        if k == "start":
            return max(self.min + 0.25, c.loop_end - 0.25)
        if k == "end":
            return max(64 * bar, c.end_marker + 16 * bar)
        return 1.0

    def _warp_modes(self, c):
        try:
            return list(c.available_warp_modes)
        except Exception:
            return [0, 1, 2, 3, 4, 6]

    # -- value --
    def _get(self):
        c = self._clip()
        if c is None:
            return 0.0
        k = self.key
        try:
            if k in NOTE_KEYS:
                return _note_measure(k, c)[0]
            if k == "strength":
                return _SHARED.quant_strength
            if k == "ram":
                return 1.0 if c.ram_mode else 0.0
            if k == "gain":
                return c.gain
            if k == "transpose":
                return float(c.pitch_coarse)
            if k == "detune":
                return float(c.pitch_fine)
            if k == "warp":
                modes = self._warp_modes(c)
                return float(modes.index(c.warp_mode) + 1) if c.warping and c.warp_mode in modes else 0.0
            if k == "loop":
                return 1.0 if c.looping else 0.0
            if k == "position":
                return c.loop_start
            if k == "length":
                return c.loop_end - c.loop_start
            if k == "start":
                return c.start_marker
            if k == "end":
                return c.end_marker
            if k == "colour":
                return float(c.color_index)
            if k == "launch":
                return 1.0 if (c.is_playing or c.is_triggered) else 0.0
            if k == "quantize":
                return float(_SHARED.clip_grid)
            if k == "active":
                return 0.0 if c.muted else 1.0
        except Exception:
            pass
        return 0.0

    def _set(self, v):
        c = self._clip()
        if c is None or not self.is_enabled:
            return
        k = self.key
        if k in NOTE_KEYS:
            return                              # note tools work by turning (step), not by value
        v = max(self.min, min(self.max, v))
        if k == "strength":
            _SHARED.quant_strength = round(v * 40) / 40.0
            return
        if k == "ram":
            c.ram_mode = bool(round(v))
            return
        if self.is_quantized:
            v = int(round(v))
        elif k in ("position", "length", "start", "end"):
            v = round(v * 4.0) / 4.0            # whole sixteenths (a flipped fader moves smoothly)
        if k == "gain":
            c.gain = v
        elif k == "transpose":
            c.pitch_coarse = v
        elif k == "detune":
            c.pitch_fine = v
        elif k == "warp":
            if v == 0:
                c.warping = False
            else:
                c.warping = True
                c.warp_mode = self._warp_modes(c)[v - 1]
        elif k == "loop":
            c.looping = bool(v)
        elif k == "position":
            if c.looping:
                c.position = v              # moves the loop, keeping its length (as on Push)
            else:
                c.loop_start = v
        elif k == "length":
            c.loop_end = c.loop_start + max(1.0 / 16, v)
        elif k == "start":
            c.start_marker = min(v, c.loop_end - 1.0 / 16)
        elif k == "end":
            c.end_marker = max(v, c.start_marker + 1.0 / 16)
        elif k == "colour":
            c.color_index = v
        elif k == "quantize":
            _SHARED.clip_grid = v
        elif k == "active":
            c.muted = not v
        # duplicate / crop: nothing to set (actions on push)

    def _set_safe(self, v):
        try:
            self._set(v)
        except Exception:
            pass                                # Live refused the value (out of its range)

    value = property(_get, _set_safe)

    @property
    def default_value(self):
        k = self.key
        if k in ("transpose", "detune"):
            return 0.0
        if k == "gain":
            return self._gain_0db()
        if k == "strength":
            return 1.0
        return None

    def _gain_0db(self):
        # Clip gain is 0..1 with no published dB curve: find 0 dB from Live's own display text.
        c = self._clip()
        if c is None:
            return None
        was = c.gain
        lo, hi = 0.0, 1.0
        try:
            for _ in range(14):
                mid = (lo + hi) / 2.0
                c.gain = mid
                txt = c.gain_display_string.lower().replace("db", "").strip()
                db = -1e9 if "inf" in txt else float(txt)
                if db < 0:
                    lo = mid
                else:
                    hi = mid
            return hi
        except Exception:
            c.gain = was
            return None

    # -- turning: steps per click (ALT/FINE: finer) --
    def step(self, clicks, fine):
        c = self._clip()
        if c is None or not self.is_enabled:
            return
        k = self.key
        if k in NOTE_KEYS:
            _note_step(k, c, clicks, fine)
            return
        if k == "strength":
            self.value = self.value + clicks * (0.025 if fine else 0.1)
            return
        if k == "gain":
            self.value = self.value + clicks * (0.0025 if fine else 0.01)
        elif k == "length" and not fine:
            self.value = _length_steps(self.value, clicks, _bar_beats(c))
        elif k == "end" and not fine:              # whole bars: off the grid snaps to the next bar
            bar = _bar_beats(c)
            v = self.value
            for _ in range(abs(clicks)):
                n = v / bar
                if abs(n - round(n)) < 1e-6:
                    v = (round(n) + (1 if clicks > 0 else -1)) * bar
                else:
                    v = (int(n) + (1 if clicks > 0 else 0)) * bar
            self.value = v
        elif k in ("position", "length", "start", "end"):
            unit = 0.25 if fine else _bar_beats(c)     # a sixteenth, or a bar
            self.value = self.value + clicks * unit
        elif k in CLIP_BUTTONS:
            pass
        else:
            self.value = self.value + clicks

    def push(self):
        c = self._clip()
        if c is None or not self.is_enabled:
            return
        k = self.key
        if k in ("loop", "active", "ram"):
            self.value = 0.0 if self.value else 1.0
        elif k == "warp":
            c.warping = not c.warping
        elif k == "quantize":
            c.quantize(QUANT_GRIDS[_SHARED.clip_grid][0], _SHARED.quant_strength)
        elif k == "duplicate":
            c.duplicate_loop()
        elif k == "crop":
            c.crop()
        elif k == "launch":
            if c.is_playing or c.is_triggered:
                c.stop()
            else:
                c.fire()
        elif k == "clear":
            c.clear_all_envelopes()
        elif k == "dupclip":                    # copy the clip into the slot below and select it
            slot = c.canonical_parent
            track = slot.canonical_parent
            slots = list(track.clip_slots)
            new = track.duplicate_clip_slot(slots.index(slot))
            song = _SHARED.song
            target = list(track.clip_slots)[new]
            song.view.highlighted_clip_slot = target
            if target.has_clip:
                song.view.detail_clip = target.clip
        else:
            d = self.default_value
            if d is not None:
                self.value = d

    def str_for_value(self, v):
        c = self._clip()
        if c is None or not self.is_enabled:
            return "-"
        k = self.key
        try:
            if k in NOTE_KEYS:
                return _note_measure(k, c)[1]
            if k == "strength":
                return "%d %%" % int(round(_SHARED.quant_strength * 100))
            if k == "ram":
                return "On" if c.ram_mode else "Off"
            if k == "gain":
                return c.gain_display_string
            if k == "transpose":
                return "%+d st" % int(v)
            if k == "detune":
                return "%+d ct" % int(v)
            if k == "warp":
                return WARP_NAMES.get(c.warp_mode, "On") if c.warping else "Off"
            if k in ("loop", "active"):
                return "On" if v else "Off"
            if k in ("position", "start", "end"):
                return _bbs(c, v)
            if k == "length":
                return _bbs(c, v, length=True)
            if k == "colour":
                return "Colour %d" % (int(v) + 1)
            if k == "quantize":                 # [brackets]: press the V-pot to act
                return "[%s]" % QUANT_GRIDS[int(v)][1]
            if k == "duplicate":
                return "[Dupl]"
            if k == "crop":
                return "[Crop]"
            if k == "dupclip":
                return "[Dupl]"
            if k == "launch":
                return "[Stop]" if v else "[Play]"
            if k == "clear":
                return "[Clear]"
        except Exception:
            pass
        return "-"

    def __eq__(self, other):
        return isinstance(other, ClipParam) and other.key == self.key

    def __ne__(self, other):
        return not self.__eq__(other)

    def __hash__(self):
        return hash(self.key)


CLIP_PARAMS_AUDIO = [ClipParam(*x) for x in CLIP_LAYOUT_AUDIO]
CLIP_PARAMS_MIDI = [ClipParam(*x) for x in CLIP_LAYOUT_MIDI]


def clip_params():
    # The layout for the clip in the Clip View: MIDI clips have their own.
    try:
        midi = bool(_SHARED.song.view.detail_clip.is_midi_clip)
    except Exception:
        midi = False
    return CLIP_PARAMS_MIDI if midi else CLIP_PARAMS_AUDIO
