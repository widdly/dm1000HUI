# Step editor, part 6: the drum view. On a clip whose track has a Drum Rack, [SEL], [SOLO] and
# [ON] of the 16 strips are a 16 x 3 matrix: 3 pads (the rack's pads with a chain, lowest first)
# x 16 steps. A press adds / removes that pad's hit. The faders and V-pots work on the focus row
# (the row last pressed; ALT + press focuses only): the editor then simply reads one pitch, the
# focus pad's note, so every step edit (velocity, length, roll, delay, OPTION + V-pot, undo)
# works on that pad unchanged. OPTION + Tab moves the pad window one pad; the Rec LEDs show the
# step playing. [F1] > STEPS > Drum switches the view off for a clip (stored in its name tag).
import time
from .settings import *
from .liveapi import notes_get, notes_remove, notes_add, notes_all, notes_replace_all
from .shared import _SHARED, _flag
from .stepdefs import *

DRUM_ROWS = (P_SELECT, P_SOLO, P_MUTE)      # matrix rows, top to bottom: lowest pad first
DRUM_LAYERS = (L_LEN, L_ROLL, L_DELAY, L_VEL, L_CHANCE)    # V-pot layers in the drum view (no Note)
DRUM_CACHE = 0.1                            # s: the rack's pad list is read at most this often


class DrumMixin(object):
    # ---- the rack and its pads ----
    def _drum_rack(self):
        # The first Drum Rack among the clip's track's devices (top level).
        track = self._lane_track()
        if track is None:
            return None
        try:
            devices = list(track.devices)
        except Exception as e:
            self._drum_log("devices: %s" % e)
            return None
        return _find_drum_rack(devices, 3)

    def _drum_pads(self):
        # The rack's pads that hold something (a chain), lowest note first.
        now = time.time()
        cache = _SHARED.drum_cache
        if cache is not None and now - cache[0] < DRUM_CACHE:
            return cache[1]
        pads = []
        rack = self._drum_rack()
        if rack is not None:
            try:
                all_pads = list(rack.drum_pads)
            except Exception as e:
                self._drum_log("drum_pads: %s" % e)
                all_pads = []
            for p in all_pads:
                try:
                    filled = len(p.chains) > 0
                except Exception as e:
                    self._drum_log("pad chains: %s" % e)
                    filled = bool(getattr(p, "name", ""))      # (fallback: a named pad)
                if filled:
                    pads.append(p)
            try:
                pads.sort(key=lambda p: p.note)
            except Exception as e:
                self._drum_log("pad note: %s" % e)
        _SHARED.drum_cache = (now, pads)
        return pads

    def _drum_log(self, text):
        # Log a drum-view problem once per kind (Log.txt), so a silent failure can be found.
        seen = _SHARED.drum_errors
        key = text.split(":")[0]
        if key not in seen:
            seen.add(key)
            self.log_message("DM1000HUI: drum view: %s" % text)

    def _drum_report(self):
        # Log what the drum view sees on this clip's track (called when the editor opens a clip).
        track = self._lane_track()
        if track is None:
            self.log_message("DM1000HUI: drum check: no track for this clip")
            return
        parts = []
        try:
            for d in track.devices:
                parts.append("%s (%s, drum=%s, pads=%s)" % (
                    getattr(d, "name", "?"), getattr(d, "class_name", "?"),
                    getattr(d, "can_have_drum_pads", "?"), hasattr(d, "drum_pads")))
        except Exception as e:
            parts.append("error %s" % e)
        _SHARED.drum_cache = None
        pads = self._drum_pads()
        self.log_message("DM1000HUI: drum check on %s: %s; filled pads %d%s" % (
            getattr(track, "name", "?"), ", ".join(parts) or "no devices", len(pads),
            " (drum view off for this clip)" if _SHARED.drum_off else ""))

    def _drum_view(self):
        # The clip is shown as a drum matrix (a Drum Rack with pads, and not switched off).
        return not _SHARED.drum_off and bool(self._drum_pads())

    def _drum_on(self):
        return _SHARED.mode == MODE_STEP and self._drum_view()

    def _drum_rows(self):
        # The (up to) 3 pads of the window, row 1 ([SEL]) first.
        pads = self._drum_pads()
        _SHARED.drum_win = max(0, min(max(0, len(pads) - len(DRUM_ROWS)), _SHARED.drum_win))
        return pads[_SHARED.drum_win:_SHARED.drum_win + len(DRUM_ROWS)]

    def _drum_focus_pad(self):
        rows = self._drum_rows()
        if not rows:
            return None
        return rows[max(0, min(len(rows) - 1, _SHARED.drum_focus))]

    def _drum_focus_pitch(self):
        # The pitch the step editor reads: the focus pad's note in the drum view, else None (all).
        if not self._drum_on():
            return None
        pad = self._drum_focus_pad()
        return pad.note if pad is not None else None

    def _drum_name(self, pad, n):
        try:
            name = pad.name
        except Exception:
            name = ""
        return (self._short(name, n) if len(name) > n else name).strip() or _note_name_safe(pad)

    # ---- input ----
    def _drum_button(self, g, port, down):
        # A matrix key: focus its row, then add / remove the hit (ALT: focus only).
        if not down or port not in DRUM_ROWS:
            return
        row = DRUM_ROWS.index(port)
        rows = self._drum_rows()
        if row >= len(rows):
            return
        _SHARED.step_group = g // 4
        if _SHARED.option:                      # OPTION: mute the pad (OPTION + ALT: solo)
            pad = rows[row]
            what = "solo" if _SHARED.alt else "mute"
            try:
                setattr(pad, what, not getattr(pad, what))
            except Exception as e:
                self.log_message("DM1000HUI: drum pad %s failed: %s" % (what, e))
            return
        if _SHARED.drum_focus != row:
            _SHARED.drum_focus = row
            self._drum_refresh()
        if _SHARED.alt:
            return
        self._step_gate(g)

    def _drum_rec(self, g, down):
        # Rec key: press and release = show that step's details (again: hide). Held + another
        # Rec key = copy every pad's hits from the held step to that one. OPTION + Rec on an
        # envelope lane: slide (OPTION + [ON] is pad mute in the drum view).
        held = _SHARED.drum_rec
        if down:
            if _SHARED.option and _SHARED.lane_sel is not None:
                self._lane_slide(g)
                return
            if held is not None and held["g"] != g:
                held["used"] = True
                self._drum_copy_step(held["g"], g)
                return
            _SHARED.drum_rec = {"g": g, "used": False}
            return
        if held is not None and held["g"] == g:
            _SHARED.drum_rec = None
            if not held["used"]:
                k = _SHARED.step_page * STEP_PAGE + g
                _SHARED.step_sel = None if _SHARED.step_sel == k else k

    def _drum_copy_step(self, src, dst):
        # Every note starting in step src's window, moved to step dst (its notes replaced).
        clip = self._step_clip()
        if clip is None:
            return
        step = self._step_len()
        first = self._step_origin(clip) + _SHARED.step_page * STEP_PAGE * step
        t_src = first + (src - WIN_BEFORE) * step
        t_dst = first + (dst - WIN_BEFORE) * step
        self._undo_touch(("copy step", src, dst))
        try:
            notes = notes_get(clip, t_src, step)
            notes_remove(clip, t_dst, step)
            notes_add(clip, [(n[0], n[1] - t_src + t_dst) + tuple(n[2:]) for n in notes])
        except Exception as e:
            self.log_message("DM1000HUI: copy step failed: %s" % e)
        self._undo_close()
        _SHARED.step_cache = None
        self._joy_message("Step %d copied to step %d" % (src + 1, dst + 1), "every pad")

    def _drum_move(self, d):
        # OPTION + Tab: the pad window one pad up / down.
        before = _SHARED.drum_win
        _SHARED.drum_win = before + d
        self._drum_rows()                       # (clamps it)
        if _SHARED.drum_win != before:
            self._drum_refresh()

    def _drum_refresh(self):
        _SHARED.step_sel = None
        _SHARED.overlay_until = 0.0
        self._undo_close()
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._last_tx = [None] * NUM_STRIPS     # the faders show another pad now
                inst._send_names()

    def _drum_layer(self, d):
        # [INC] / [DEC] in the drum view: Length, Roll, Delay, Velocity.
        cur = _SHARED.step_layer if _SHARED.step_layer in DRUM_LAYERS else DRUM_LAYERS[0]
        _SHARED.step_layer = DRUM_LAYERS[(DRUM_LAYERS.index(cur) + d) % len(DRUM_LAYERS)]

    # ---- [F1] > DRUM: the euclidean generator and Clear row (the focus pad, this page) ----
    def _drum_menu_turn(self, item, d):
        if item == "dr_hits":
            _SHARED.drum_hits = max(0, min(STEP_PAGE, _SHARED.drum_hits + d))
        elif item == "dr_rot":
            _SHARED.drum_rot = (_SHARED.drum_rot + d) % STEP_PAGE
        else:
            self._joy_message("%s: press the SELECT key" % ("Write row" if item == "dr_write" else "Clear row"),
                              "under the knob")

    def _drum_menu_cell(self, item):
        # (value text, 0-1 position) of a DRUM item.
        if item == "dr_hits":
            return ("%d of 16" % _SHARED.drum_hits, _SHARED.drum_hits / float(STEP_PAGE))
        if item == "dr_rot":
            return ("%d" % _SHARED.drum_rot, _SHARED.drum_rot / float(STEP_PAGE - 1))
        pad = self._drum_focus_pad()
        return ("SEL:" + (self._drum_name(pad, 5) if pad is not None else "-"), 0.0)

    def _drum_menu_enter(self, item):
        if item == "dr_write":
            self._drum_write_row(self._drum_euclid(_SHARED.drum_hits, _SHARED.drum_rot))
        elif item == "dr_clear":
            self._drum_write_row([])

    def _drum_euclid(self, hits, rot):
        # The page's steps (0-15) of an even (euclidean) spread of hits, turned by rot steps.
        return [i for i in range(STEP_PAGE) if (((i - rot) % STEP_PAGE) * hits) % STEP_PAGE < hits]

    def _drum_write_row(self, steps):
        # Replace the focus pad's notes on this page with one hit on each of steps (one undo step).
        clip = self._step_clip()
        pad = self._drum_focus_pad()
        if clip is None or pad is None:
            return
        step = self._step_len()
        t0 = self._step_origin(clip) + _SHARED.step_page * STEP_PAGE * step
        total = self._step_total(clip)
        first = _SHARED.step_page * STEP_PAGE
        length = LENGTHS[_SHARED.step_deflen] * step
        self._undo_touch(("drum row", pad.note))
        try:
            notes_remove(clip, t0 - WIN_BEFORE * step, STEP_PAGE * step, pad.note, 1)
            notes_add(clip, [(pad.note, t0 + i * step, length, _SHARED.step_defvel + 1, False)
                             for i in steps if first + i < total])
        except Exception as e:
            self.log_message("DM1000HUI: drum row write failed: %s" % e)
        self._undo_close()
        _SHARED.step_cache = None
        _SHARED.step_mem = {}
        self._joy_message("%s: %s" % (self._drum_name(pad, 12),
                                      "%d hits written" % len(steps) if steps else "row cleared"),
                          "page %d" % (_SHARED.step_page + 1))

    # ---- what the desk shows ----
    def _drum_leds(self, s):
        g = self._unit + s
        rows = [] if _SHARED.menu else self._drum_rows()
        for i, port in enumerate(DRUM_ROWS):
            lit = False
            if i < len(rows):
                st = self._step_page_data(rows[i].note)[g] if 0 <= g < STEP_PAGE else None
                lit = bool(st and st["on"])
            self._send_led(s, port, (not lit) if port == P_MUTE else lit)
        self._send_led(s, P_REC, (not _SHARED.menu) and self._step_playing(g))

    def _drum_lines(self):
        # Top: the window's pads (* = focus row). Bottom: the focus row's four steps in the layer.
        rows = self._drum_rows()
        top = ""
        for i, pad in enumerate(rows):
            mark = "*" if i == _SHARED.drum_focus else " "
            state = "S" if _flag(pad, "solo") else "M" if _flag(pad, "mute") else ""
            top += (mark + self._drum_name(pad, 11 - len(state)) + (" " + state if state else "")).ljust(13)[:13]
        g0 = _SHARED.step_group * 4
        bottom = ""
        for g in range(g0, g0 + 4):
            st = self._step(g)
            bottom += (self._step_text(st, _SHARED.step_layer, True) if st else "").ljust(10)[:10]
        return (top[:40], self._with_pos(bottom))

    def _drum_short(self):
        pad = self._drum_focus_pad()
        return self._drum_name(pad, 4)[:4].ljust(4) if pad is not None else "Drum"


def _find_drum_rack(devices, depth):
    # The first Drum Rack in devices, looking inside racks' chains too (a kit wrapped in an
    # Instrument Rack), up to depth levels.
    for d in devices:
        if _is_drum_rack(d):
            return d
    if depth > 0:
        for d in devices:
            try:
                chains = list(d.chains) if getattr(d, "can_have_chains", False) else []
            except Exception:
                chains = []
            for c in chains:
                try:
                    found = _find_drum_rack(list(c.devices), depth - 1)
                except Exception:
                    found = None
                if found is not None:
                    return found
    return None


def _is_drum_rack(d):
    try:
        if getattr(d, "can_have_drum_pads", False):
            return True
    except Exception:
        pass
    return getattr(d, "class_name", "") == "DrumGroupDevice"


def _note_name_safe(pad):
    try:
        return NOTE_NAMES[pad.note % 12] + str(pad.note // 12 - 2)
    except Exception:
        return "pad"
