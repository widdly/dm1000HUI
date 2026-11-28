# Step editor, part 3: what the desk shows. Fader / ring / cell proxies (shaped like device
# parameters so the shared fader and display code can use them), the strip names, LEDs, rings,
# the playhead on the meters and the 2x40. See stepedit.py for the overview.
import math
from .settings import *
from .shared import _SHARED, _flag
from .clipparam import _note_name, _bbs
from .stepdefs import *
from .stepdefs import _len_text, _setting_text


class StepVelocity(object):
    # Strip g's fader in the editor: the step's velocity, 0 = step off (fader parked).
    min = 0.0
    max = 127.0
    is_quantized = False
    is_enabled = True
    default_value = None
    name = "Velocity"

    def __init__(self, owner, g):
        self._owner = owner
        self._g = g

    def _get(self):
        st = self._owner._step(self._g)
        return float(st["vel"]) if st and st["on"] else 0.0

    def _put(self, v):
        self._owner._step_set_velocity(self._g, v)
    value = property(_get, _put)

    def str_for_value(self, v):
        return "v%d" % int(round(v))


class StepLane(object):
    # Strip g's fader while a lock lane is on the faders: the lane parameter's value on that step
    # (its lock, else the base). Moving it locks the step. Shaped like the real parameter.
    is_enabled = True
    default_value = None

    def __init__(self, owner, g, p):
        self._owner = owner
        self._g = g
        self._p = p
        self.name = p.name
        self.min = p.min
        self.max = p.max
        self.is_quantized = getattr(p, "is_quantized", False)
        self.canonical_parent = getattr(p, "canonical_parent", None)

    def _get(self):
        return self._owner._lane_value(self._g)

    def _put(self, v):
        self._owner._lane_set(self._g, v)
    value = property(_get, _put)

    def str_for_value(self, v):
        return self._p.str_for_value(v)


class StepRing(object):
    # Strip g's V-pot ring in the editor: the current layer's value as a position.
    min = 0.0
    max = 1.0
    is_quantized = True
    is_enabled = True
    default_value = None
    name = "Step"

    def __init__(self, owner, g):
        self._owner = owner
        self._g = g

    @property
    def value(self):
        return self._owner._step_ring_frac(self._g)

    def str_for_value(self, v):
        return ""


class StepCell(object):
    # One of the 4 cells over the knobs below the display: a setting or a step, shaped like a
    # parameter so the display and knob-ring code of the other editors can show it.
    min = 0.0
    max = 1.0
    is_quantized = False
    is_enabled = True
    default_value = None

    def __init__(self, name, text, frac):
        self.name = name
        self._text = text
        self.value = max(0.0, min(1.0, frac))

    def str_for_value(self, v):
        return self._text


def _compact_value(text, n):
    # A parameter's value text in n characters: spaces out, then the unit, then cut.
    text = text.replace(" ", "")
    if len(text) > n:
        for unit, keep in (("kHz", "k"), ("Hz", ""), ("dB", ""), ("ms", ""), ("st", ""),
                           ("ct", ""), ("s", "")):
            if text.endswith(unit) and len(text) > len(unit):
                text = text[:-len(unit)] + keep
                break
    return text[:max(1, n)]


class StepViewMixin(object):
    # ---- what the desk shows: strips, LEDs, rings, meters ----
    def _step_layer_short(self):
        return LAYERS[_SHARED.step_layer]

    def _step_text(self, st, layer, wide):
        # A step's value on a layer: wide = a 9-character 2x40 cell, else a 4-character strip.
        # The one place that says how each layer reads.
        if not st["on"]:
            if st["covered"] is not None:
                return "roll" if wide else " ..."
            return "--" if wide else "----"
        step = self._step_len()
        if layer == L_NOTE:
            note = ("~" if st["loose"] else "") + _note_name(st["root"])
            if not wide:
                return note + ("*" if st["chord"] and not st["loose"] else "")
            if st["chord"] and not st["loose"]:
                note += {"maj": "M", "min": "m"}.get(st["chord"], st["chord"])
            vel = " v%d" % st["vel"]
            return note + vel if len(note + vel) <= 9 else note[:9]
        if layer == L_LEN:
            text = _len_text(st["dur"] / step)
            if self._is_glide(st):
                return (text + " glide" if len(text) <= 3 else text) if wide else "glid"
            return text
        if layer == L_ROLL:
            if not st["rate"]:
                return "off"
            label = ROLL_LABELS[min(range(len(ROLL_RATES)), key=lambda i: abs(ROLL_RATES[i] - st["rate"]))]
            label += {"up": "^", "dn": "v"}.get(st["shape"], "")
            return "%s x%d" % (label, self._roll_hits(st)) if wide else label
        if layer == L_CHANCE:
            pct = int(round(st.get("chance", 1.0) * 100))
            text = "%d%%" % pct
            return text + " " + "#" * int(round(pct / 25.0)) if wide else text
        if layer == L_DELAY:
            pct = int(round((st["start"] - st["t0"]) / step * 100))
            text = "%+d" % pct if pct else "0"
            return text + ("%" if wide and st["start"] != st["t0"] else "")
        if wide:
            return "%d %s" % (st["vel"], "#" * int(round(st["vel"] / 127.0 * 5)))
        return "%d" % st["vel"]

    def _step_scribble(self, s):
        if self._audio_view():
            return self._audio_scribble(s)
        g = self._unit + s
        st = self._step(g)
        if st is None:
            return "    "
        if _SHARED.step_solo and st["on"]:
            options = self._chord_options(st["root"])
            cur = self._chord_index(st, options)
            label = options[cur][0].split(" ")[-1] if cur else (st["chord"] or "note")
            return label[:4].ljust(4)
        return self._step_text(st, _SHARED.step_layer, False)[:4].ljust(4)

    def _step_ring_frac(self, g):
        st = None if _SHARED.menu else self._step(g)
        if st is not None and self._audio_view():
            return self._audio_ring_frac(g)     # the audio view: the V-pot lane's value
        if not st or not st["on"]:
            return 0.0
        layer = _SHARED.step_layer
        step = self._step_len()
        if layer == L_LEN:
            return min(1.0, st["dur"] / step / 4.0)
        if layer == L_ROLL:
            cur = (st["rate"], st["shape"] if st["rate"] else "")
            return (ROLLS.index(cur) if cur in ROLLS else 0) / float(len(ROLLS) - 1)
        if layer == L_DELAY:
            return (st["start"] - st["t0"]) / step + 0.5
        if layer == L_VEL:
            return st["vel"] / 127.0
        if layer == L_CHANCE:
            return st.get("chance", 1.0)
        return max(0.0, min(1.0, (st["root"] - self._page_low()) / 24.0))

    def _step_leds(self, s):
        if self._audio_view():
            self._audio_leds(s)
            return
        if self._drum_on():
            self._drum_leds(s)
            return
        g = self._unit + s
        st = None if _SHARED.menu else self._step(g)
        on = bool(st and st["on"])
        self._send_led(s, P_SELECT, on)
        if _SHARED.option and _SHARED.lane_sel is not None:     # OPTION, lock lane: slides
            lit = st is not None and self._lane_sliding(g)
        elif _SHARED.option:                    # OPTION held: [ON] shows glide
            lit = on and self._is_glide(st)
        else:                                   # a lock lane on the faders: [ON] = step locked
            lit = st is not None and self._lane_locked(g)
        self._send_led(s, P_MUTE, not lit)      # (the HUI mute LED is the inverse of [ON])
        self._send_led(s, P_SOLO, bool(on and len(st["pitches"]) > 1))
        self._send_led(s, P_REC, False)

    def _step_meter_level(self, s):
        # Playhead: the meter of the step playing now shows its velocity (1-127 -> 12 segments),
        # never less than the bottom 2 segments, so an empty or very quiet step still shows.
        g = self._unit + s
        if not self._step_playing(g):
            return 0
        if self._lane_param(_SHARED.lane_sel) is not None:     # a lock lane: its value
            level = int(round(self._lane_meter_frac(g) * 12))
        else:
            st = self._step(g)
            level = int(round(st["vel"] / 127.0 * 12)) if st and st["on"] else 0
        return max(PLAYHEAD_MIN, level)

    def _step_playing(self, g):
        clip = self._step_clip()
        if clip is None or not _flag(clip, "is_playing"):
            return False
        try:
            pos = clip.playing_position - self._step_origin(clip)
        except Exception:
            return False
        return int(math.floor(pos / self._step_len() + 1e-6)) == _SHARED.step_page * STEP_PAGE + g

    # ---- the 2x40: four cells over the knobs, or a special screen ----
    def _step_position(self, st):
        # The step's place as Live's clip view numbers it: bar.beat.sixteenth ("2.3.1"); on a
        # triplet grid bar.beat and the triplet within the beat ("1.2 t3").
        clip = self._step_clip()
        t = st["t0"]
        if STEP_GRIDS[_SHARED.step_grid][2]:
            try:
                den = clip.signature_denominator
            except Exception:
                den = 4
            beat = 4.0 / den
            pos = _bbs(clip, t).rsplit(".", 1)[0]
            return "%s t%d" % (pos, int(round((t % beat) / (beat / 3.0))) % 3 + 1)
        return _bbs(clip, t)

    def _step_cell(self, g):
        if self._audio_view():
            return self._audio_cell(g)
        st = self._step(g)
        if st is None:
            return None
        name = self._step_position(st)
        if self._step_playing(g):
            name += " >"
        p = self._lane_param(_SHARED.lane_sel)
        if p is not None:                       # an envelope lane on the faders: note + its value
            note = self._step_text(st, L_NOTE, False).strip() if st["on"] else "--"
            try:
                value = p.str_for_value(self._lane_value(g))
            except Exception:
                value = "?"
            mark = "*" if self._lane_locked(g) else ""      # * = set on this step, else the base
            room = 9 - len(note) - 1 - len(mark)
            return StepCell(name, "%s %s%s" % (note, _compact_value(value, room), mark),
                            self._lane_meter_frac(g))
        return StepCell(name, self._step_text(st, _SHARED.step_layer, True),
                        self._step_ring_frac(g) if st["on"] else 0.0)

    def _step_cells(self):
        # The 4 cells over the knobs below the display: the group of four steps.
        g0 = _SHARED.step_group * 4
        return [self._step_cell(g) for g in range(g0, g0 + 4)]

    def _step_pos_tag(self):
        return "%d/4" % (_SHARED.step_group + 1)     # which group of four, as in the other editors

    def _cell_lines(self, cells):
        top, bottom = "", ""
        for p in cells:
            if p is None:
                top += " " * 10
                bottom += " " * 10
            else:
                top += p.name[:9].ljust(10)
                bottom += p.str_for_value(p.value)[:9].ljust(10)
        return (top, self._with_pos(bottom))

    def _step_lines(self):
        clip = self._step_clip()
        if clip is None:
            return self._step_empty_lines()
        if _SHARED.lane_assign is not None:
            return self._lane_lines()
        if _SHARED.step_solo:
            g = _SHARED.step_chord_view if _SHARED.step_chord_view in _SHARED.step_solo else \
                sorted(_SHARED.step_solo)[0]
            return self._chord_lines(g)
        if self._drum_on() and _SHARED.step_sel is None and not _SHARED.option:
            return self._drum_lines()
        first = _SHARED.step_page * STEP_PAGE
        total = self._step_total(clip)
        top = "%-5s %d-%d/%d  %s %s%s %s" % (
            LAYER_NAMES[_SHARED.step_layer].upper()[:5], first + 1, min(total, first + STEP_PAGE), total,
            NOTE_NAMES[_SHARED.step_key], STEP_SCALES[_SHARED.step_scale][0],
            " L" if _SHARED.step_lock else "", STEP_GRIDS[_SHARED.step_grid][0])
        if self._drum_on():                     # the drum view: the focus pad, not key / scale
            top = "%-5s %d-%d/%d  %s  %s" % (
                LAYER_NAMES[_SHARED.step_layer].upper()[:5], first + 1, min(total, first + STEP_PAGE),
                total, self._drum_name(self._drum_focus_pad(), 14), STEP_GRIDS[_SHARED.step_grid][0])
        audio = self._audio_view()
        if audio:                               # the audio view: the lane on the faders
            top = self._audio_top(first, total)
        sel = _SHARED.step_sel
        if sel is not None and first <= sel < first + STEP_PAGE:
            st = self._step(sel - first)
            if audio:
                bottom = self._audio_detail(sel)
            elif st and st["on"]:
                extras = [x for x in ("glide" if self._is_glide(st) else "",
                                      "roll " + self._step_text(st, L_ROLL, True) if st["rate"] else "",
                                      "dly " + self._step_text(st, L_DELAY, False)
                                      if abs(st["start"] - st["t0"]) > 1e-4 else "",
                                      "ch " + self._step_text(st, L_CHANCE, False)
                                      if st.get("chance", 1.0) < 1.0 else "")
                          if x]
                bottom = "%d: %s%s v%d %s %s" % (
                    sel + 1, _note_name(st["root"]), (" " + st["chord"]) if st["chord"] else "", st["vel"],
                    "len " + _len_text(st["dur"] / self._step_len()), " ".join(extras))
            else:
                bottom = "Step %d: %s" % (sel + 1, "under a roll" if st and st["covered"] is not None else "off")
        elif _SHARED.option and audio:
            bottom = "OPTION: V-pot / fader = all set  [ON] = slide"
        elif _SHARED.option:
            bottom = "OPTION: V-pot = all steps  [ON] = %s" % (
                "slide" if _SHARED.lane_sel is not None else "glide")
        else:
            return self._cell_lines(self._step_cells())
        return (top[:40], bottom[:40])

    def _chord_lines(self, g):
        # 2x40 while [SOLO] is held: the step's chord, and the list around it.
        st = self._step(g)
        number = _SHARED.step_page * STEP_PAGE + g + 1
        if not st or not st["on"]:
            return ("CHORD step %d: off" % number, "turn the V-pot to add a note")
        options = self._chord_options(st["root"])
        cur = self._chord_index(st, options)
        name = options[cur][0] if cur else (st["chord"] or "single note")
        top = "CHORD %d: %s %s%s" % (number, _note_name(st["root"]), name,
                                     "  (scale)" if self._diatonic() else "")
        names = [(o[0].split(" ")[0] or "note") for o in options]
        lo = max(0, min(len(names) - 6, cur - 2))
        cells = [("[%s]" if i == cur else " %s ") % names[i] for i in range(lo, min(len(names), lo + 6))]
        return (top[:40], "".join(cells)[:40])

    def _step_empty_lines(self):
        # No MIDI clip under the editor: say where it is and what to do.
        song = self.song()
        try:
            track = song.view.selected_track
            slot = self._step_slot()
            if slot is not None:
                n = list(track.clip_slots).index(slot)
                scene = song.scenes[n].name.strip() or "Scene %d" % (n + 1)
                what = "audio clip" if slot.has_clip else "empty"
                hint = "  INSERT: new" if not slot.has_clip and _flag(track, "has_midi_input") else ""
                where = "%s: %s (%s)%s" % (track.name, scene, what, hint)
            else:
                where = "%s: no clip" % track.name
        except Exception:
            where = ""
        return ("Select a clip or press AUX6 to exit", where[:40])
