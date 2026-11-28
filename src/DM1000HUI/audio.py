# Step editor, part 7: the audio view. On an audio clip, [AUX6] from clip mode opens the step
# editor's audio view: a step is one slot of the grid (1/16 by default, 16 steps = a page), and
# everything a step does is written as the clip's own envelopes, with the lanes of steplock.py.
# Lane 1 is the track's Volume: a track with no lanes gets the lane kit (Volume, Pan, Send A), and
# a lane is always on the faders. The V-pots play a second lane (Pan when the track has it; [INC] /
# [DEC] choose another), so each step has two parameters at hand. [SEL] = step mute (the Volume
# envelope at its minimum on that step; again: back as it was), [ON] = clear the step on the fader
# lane (OPTION + [ON]: slide), [SOLO] = accent (the step's Volume AUDIO_ACCENT above the rest;
# again: back), V-pot = that step's value on the V-pot lane (ALT finer; OPTION: every set step on
# the page moves together), V-pot push = that step back to the lane's base (OPTION + push: the
# step's details). The V-pots can also play Nudge (warp.py: the clip's warp markers). Page tools
# act on the envelope steps; the audio itself is never touched.
from .settings import *
from .shared import _SHARED, _flag
from .stepdefs import *
from .steplock import LANES, LANE_EPS
from .stepview import StepCell, _compact_value
from .warp import WARP_LAYERS, WARP_NAMES

AUDIO_POT = 0.02            # V-pot: one click moves its lane's value by this much of the range
AUDIO_POT_ALT = 0.004       # ALT held
AUDIO_ACCENT = 0.075        # [SOLO] accent: the step's Volume this much above the base (0 dB -> about +3 dB)


class AudioStepMixin(object):
    # ---- the view ----
    def _audio_view(self):
        # The editor's clip is an audio clip.
        clip = self._step_clip()
        return clip is not None and _flag(clip, "is_audio_clip")

    def _audio_on(self):
        return _SHARED.mode == MODE_STEP and self._audio_view()

    # ---- the lanes: kit, the Volume (mute) lane, always one on the faders ----
    def _audio_volume(self):
        track = self._lane_track()
        try:
            return track.mixer_device.volume
        except Exception:
            return None

    def _audio_mute_find(self):
        # The lane holding the track's Volume, or None.
        vol = self._audio_volume()
        if vol is None:
            return None
        for k in range(LANES):
            if self._lane_param(k) is not None and self._lanes()[k] == vol:
                return k
        return None

    def _audio_mute_lane(self):
        # The Volume lane; put in the first free lane (lane 1 first) if no lane holds it.
        k = self._audio_mute_find()
        if k is not None:
            return k
        vol = self._audio_volume()
        if vol is None:
            return None
        for k in range(LANES):
            if self._lane_param(k) is None:
                self._lanes()[k] = vol
                _SHARED.lane_cache.pop(k, None)
                _SHARED.lane_has.pop(k, None)
                return k
        return None

    def _audio_kit(self):
        # A track with no lanes: Volume, Pan and Send A on lanes 1-3. True if the kit was put in.
        if any(self._lane_param(k) is not None for k in range(LANES)):
            return False
        track = self._lane_track()
        try:
            m = track.mixer_device
            kit = [m.volume, m.panning] + list(m.sends)[:1]
        except Exception:
            return False
        lanes = self._lanes()
        for k, p in enumerate(kit):
            lanes[k] = p
        _SHARED.lane_cache = {}
        _SHARED.lane_has = {}
        return True

    def _audio_keep_lane(self):
        # The faders always show a lane in the audio view: the Volume lane when none is selected.
        if self._lane_param(_SHARED.lane_sel) is not None:
            return
        k = self._audio_mute_lane()
        if k is not None and k != _SHARED.lane_sel:
            _SHARED.lane_sel = k
            self._lane_refresh()

    def _audio_setup(self):
        # A new audio clip under the editor.
        _SHARED.audio_kit = self._audio_kit()
        self._audio_keep_lane()

    # ---- the V-pot lane: a second lane (Pan by default), chosen with [INC] / [DEC] ----
    def _audio_pot_choices(self):
        # What the V-pots can play: every assigned lane but the one on the faders, then Nudge
        # (warp.py).
        lanes = [k for k in range(LANES) if self._lane_param(k) is not None and k != _SHARED.lane_sel]
        return lanes + list(WARP_LAYERS)

    def _audio_pot_lane(self):
        # The V-pot lane (a lane number, or "nudge"): the one chosen, else Pan, else the first
        # other lane, else Nudge.
        choices = self._audio_pot_choices()
        if _SHARED.audio_pot in choices:
            return _SHARED.audio_pot
        track = self._lane_track()
        try:
            pan = track.mixer_device.panning
        except Exception:
            pan = None
        for k in choices:
            if k not in WARP_LAYERS and self._lanes()[k] == pan:
                return k
        return choices[0]

    def _audio_pot_cycle(self, d):
        # [INC] / [DEC]: the next / previous lane on the V-pots.
        choices = self._audio_pot_choices()
        cur = self._audio_pot_lane()
        i = choices.index(cur) if cur in choices else -1
        k = choices[(i + d) % len(choices)]
        _SHARED.audio_pot = k
        if k in WARP_LAYERS:
            clip = self._step_clip()
            first = "V-pots: %s (warp markers)" % WARP_NAMES[k]
            if clip is not None and not _flag(clip, "warping"):
                first = "V-pots: %s - clip not warped" % WARP_NAMES[k]
        else:
            first = "V-pots: ENV %d %s" % (k + 1, self._lane_name(self._lane_param(k)))
        fp = self._lane_param(_SHARED.lane_sel)
        self._joy_message(first[:40], ("faders: ENV %d %s" % (_SHARED.lane_sel + 1, self._lane_name(fp))
                                       if fp is not None else "faders: -")[:40])
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._knob_cache = [None] * NUM_STRIPS
                inst._send_names()

    def _audio_value(self, k, g):
        # Lane k's value on page step g: its set value, else the base.
        data = self._lane_read(k)
        return data["locks"].get(_SHARED.step_page * STEP_PAGE + g, data["base"])

    def _audio_pot_label(self, n):
        # The V-pot lane's name in n characters, or "-".
        k = self._audio_pot_lane()
        if k in WARP_LAYERS:
            return WARP_NAMES[k][:n]
        pot = self._lane_param(k)
        return self._audio_label(pot, n) if pot is not None else "-"

    def _audio_hello(self, clip):
        p = self._lane_param(_SHARED.lane_sel)
        if not _flag(clip, "warping"):
            second = "Not warped: steps follow the beat grid"
        elif p is None:
            second = "No free lane for Volume: hold a ROUTING"
        else:
            second = "Faders: %s  V-pots: %s" % (self._audio_label(p, 8), self._audio_pot_label(8))
        self._joy_message("AUDIO EDITOR: %s" % self._clip_title(clip), second[:40])
        self.log_message("DM1000HUI: audio editor on %s, grid %s, lane %s%s" % (
            clip.name, STEP_GRIDS[_SHARED.step_grid][0],
            self._lane_name(p) if p is not None else "-", ", kit" if _SHARED.audio_kit else ""))

    # ---- step mute: the Volume lane at its minimum ----
    def _audio_muted(self, g):
        k = self._audio_mute_find()
        if k is None:
            return False
        p = self._lane_param(k)
        v = self._lane_read(k)["locks"].get(_SHARED.step_page * STEP_PAGE + g)
        return v is not None and v <= p.min + LANE_EPS * (p.max - p.min)

    def _audio_mute(self, g):
        # [SEL]: mute the step (remembering a Volume value it had), or let it play again. Each press
        # is logged with what Live reads back (Log.txt), to check it on the desk.
        if self._step(g) is None:
            self.log_message("DM1000HUI: step mute %d: no step there (clip has %d steps)" % (
                _SHARED.step_page * STEP_PAGE + g + 1, self._step_total(self._step_clip())))
            return
        k = self._audio_mute_lane()
        if k is None:
            self.log_message("DM1000HUI: step mute: no lane for Volume")
            self._joy_message("No free envelope lane for Volume", "hold a ROUTING key to clear one")
            return
        p = self._lane_param(k)
        s = _SHARED.step_page * STEP_PAGE + g
        data = self._lane_read(k)
        locks, slides = dict(data["locks"]), set(data["slides"])
        mem = _SHARED.step_mem
        if self._audio_muted(g):
            old = mem.pop(("mute", s), None)
            if old is None:
                locks.pop(s, None)
            else:
                locks[s] = old
        else:
            if s in locks:
                mem[("mute", s)] = locks[s]
            locks[s] = p.min
            slides.discard(s)
        was = self._audio_muted(g)
        ok = self._lane_change(k, locks, slides, [s], ("mute", s))
        self._undo_close()
        try:
            clip = self._step_clip()
            env = clip.automation_envelope(p)
            t = self._step_origin(clip) + s * self._step_len() + self._step_len() * 0.5
            back = "%.3f" % env.value_at_time(t) if env is not None else "no envelope"
        except Exception as e:
            back = "read failed: %s" % e
        self.log_message("DM1000HUI: step mute %d (%s): %s, lane %d %s, wrote %s, Live reads %s" % (
            s + 1, "unmute" if was else "mute", "ok" if ok else "write failed", k + 1,
            self._lane_name(p), "%.3f" % locks[s] if s in locks else "base", back))
        _SHARED.step_group = g // 4
        _SHARED.overlay_until = 0.0

    # ---- [SOLO]: accent, the step's Volume above the rest ----
    def _audio_accented(self, g):
        k = self._audio_mute_find()
        if k is None:
            return False
        p = self._lane_param(k)
        data = self._lane_read(k)
        v = data["locks"].get(_SHARED.step_page * STEP_PAGE + g)
        return v is not None and v > data["base"] + LANE_EPS * (p.max - p.min)

    def _audio_accent(self, g):
        # [SOLO]: the step's Volume AUDIO_ACCENT above the base (remembering a value it had);
        # again: back as it was. A muted step stays muted.
        if self._step(g) is None:
            return
        if self._audio_muted(g):
            self._joy_message("Step %d is muted" % (_SHARED.step_page * STEP_PAGE + g + 1),
                              "[SEL] lets it play first")
            return
        k = self._audio_mute_lane()
        if k is None:
            self._joy_message("No free envelope lane for Volume", "hold a ROUTING key to clear one")
            return
        p = self._lane_param(k)
        s = _SHARED.step_page * STEP_PAGE + g
        data = self._lane_read(k)
        locks, slides = dict(data["locks"]), set(data["slides"])
        mem = _SHARED.step_mem
        if self._audio_accented(g):
            old = mem.pop(("accent", s), None)
            if old is None:
                locks.pop(s, None)
            else:
                locks[s] = old
        else:
            if s in locks:
                mem[("accent", s)] = locks[s]
            locks[s] = min(p.max, data["base"] + AUDIO_ACCENT * (p.max - p.min))
            slides.discard(s)
        self._lane_change(k, locks, slides, [s], ("accent", s))
        self._undo_close()
        _SHARED.step_group = g // 4
        _SHARED.overlay_until = 0.0

    # ---- V-pot push: the step back to the V-pot lane's base (Nudge: on the grid) ----
    def _audio_reset(self, g):
        k = self._audio_pot_lane()
        _SHARED.step_group = g // 4
        if k in WARP_LAYERS:
            self._warp_reset(k, g)
            return
        p = self._lane_param(k)
        if p is None or self._step(g) is None:
            return
        s = _SHARED.step_page * STEP_PAGE + g
        data = self._lane_read(k)
        if s not in data["locks"]:
            self._joy_message("Step %d: %s at its base already" % (s + 1, self._audio_label(p, 10)), "")
            return
        locks, slides = dict(data["locks"]), set(data["slides"])
        locks.pop(s, None)
        slides.discard(s)
        self._lane_change(k, locks, slides, [s], ("audio reset", k, s))
        self._undo_close()
        self._joy_message("Step %d: %s back to the base" % (s + 1, self._audio_label(p, 10)), "")

    # ---- input ----
    def _audio_turn(self, g, clicks):
        # V-pot: the V-pot lane's value on that step (OPTION: every set step on the page).
        if g in _SHARED.step_on:
            _SHARED.step_on[g] = True           # ([ON] held: no clear on release)
        k = self._audio_pot_lane()
        if k in WARP_LAYERS:
            self._warp_turn(k, g, clicks)
            return
        p = self._lane_param(k)
        if p is None or self._step(g) is None:
            return
        _SHARED.step_group = g // 4
        if getattr(p, "is_quantized", False):
            delta = float(clicks)
        else:
            delta = clicks * (p.max - p.min) * (AUDIO_POT_ALT if _SHARED.alt else AUDIO_POT)
        data = self._lane_read(k)
        locks = dict(data["locks"])
        if _SHARED.option:
            first = _SHARED.step_page * STEP_PAGE
            steps = [s for s in locks if first <= s < first + STEP_PAGE]
            if not steps:
                self._joy_message("No envelope steps on this page", "OPTION + V-pot moves them all")
                return
            key = ("audio all", k)
        else:
            s = _SHARED.step_page * STEP_PAGE + g
            locks.setdefault(s, data["base"])
            steps = [s]
            key = ("audio pot", k, g)
        for s in steps:
            locks[s] = max(p.min, min(p.max, locks[s] + delta))
        self._lane_change(k, locks, set(data["slides"]), steps, key)
        _SHARED.overlay_until = 0.0

    def _audio_button(self, g, port, down):
        _SHARED.step_group = g // 4
        if port == P_SELECT:
            if down:
                self._audio_mute(g)
            return
        if port == P_MUTE:                      # [ON]: clear the step (OPTION: slide)
            if down:
                if _SHARED.option:
                    self._lane_slide(g)
                else:
                    _SHARED.step_on[g] = False
            elif g in _SHARED.step_on:
                if not _SHARED.step_on.pop(g):
                    self._lane_unlock(g)
        if port == P_SOLO:                      # [SOLO]: accent
            if down:
                self._audio_accent(g)
            return
        # the Rec keys have no job in the audio view

    # ---- what the desk shows ----
    def _audio_value_text(self, g, n, k=None):
        # Lane k's value (default: the fader lane) on step g in n characters ("mute" for a muted
        # step on the Volume lane).
        k = _SHARED.lane_sel if k is None else k
        if k in WARP_LAYERS:
            return self._warp_text(k, g, n)
        p = self._lane_param(k)
        if p is None:
            return "-"
        if k == self._audio_mute_find() and self._audio_muted(g):
            return "mute"
        try:
            text = p.str_for_value(self._audio_value(k, g))
        except Exception:
            text = "?"
        return _compact_value(text, n)

    def _audio_scribble(self, s):
        # The strip shows the V-pot lane (the fader shows its own lane by its position);
        # "mute" on a muted step.
        g = self._unit + s
        if self._step(g) is None:
            return "    "
        if self._audio_muted(g):
            return "mute"
        return self._audio_value_text(g, 4, self._audio_pot_lane())[:4].ljust(4)

    def _audio_ring_frac(self, g):
        k = self._audio_pot_lane()
        if k in WARP_LAYERS:
            return self._warp_ring(k, g)
        p = self._lane_param(k)
        if p is None or p.max == p.min:
            return 0.0
        return (self._audio_value(k, g) - p.min) / (p.max - p.min)

    def _audio_cell(self, g):
        st = self._step(g)
        if st is None:
            return None
        name = self._step_position(st) + (" >" if self._step_playing(g) else "")
        mark = "*" if self._lane_locked(g) else ""      # * = set on this step, else the base
        return StepCell(name, self._audio_value_text(g, 9 - len(mark)) + mark, self._lane_meter_frac(g))

    def _audio_leds(self, s):
        # [SEL] lit = the step plays (not muted); [ON] lit = set on the lane (OPTION: slides);
        # [SOLO] lit = accented.
        g = self._unit + s
        st = None if _SHARED.menu else self._step(g)
        self._send_led(s, P_SELECT, st is not None and not self._audio_muted(g))
        if _SHARED.option:
            lit = st is not None and self._lane_sliding(g)
        else:
            lit = st is not None and self._lane_locked(g)
        self._send_led(s, P_MUTE, not lit)      # (the HUI mute LED is the inverse of [ON])
        self._send_led(s, P_SOLO, st is not None and self._audio_accented(g))
        self._send_led(s, P_REC, False)

    def _audio_label(self, p, n=8):
        # A lane's name in n characters: "Track Volume" -> "Volume", "Track Panning" -> "Pan".
        name = {"Track Volume": "Volume", "Track Panning": "Pan"}.get(p.name, p.name)
        return self._short(name, n).strip()

    def _audio_top(self, first, total):
        p = self._lane_param(_SHARED.lane_sel)
        return "AUDIO %d-%d/%d F:%s V:%s %s" % (
            first + 1, min(total, first + STEP_PAGE), total,
            self._audio_label(p, 6) if p is not None else "-",
            self._audio_pot_label(6), STEP_GRIDS[_SHARED.step_grid][0])

    def _audio_detail(self, sel):
        # The 2x40's bottom line for the step shown with a V-pot push.
        g = sel - _SHARED.step_page * STEP_PAGE
        st = self._step(g)
        p = self._lane_param(_SHARED.lane_sel)
        if st is None or p is None:
            return "Step %d" % (sel + 1)
        mark = "~" if self._lane_sliding(g) else "*" if self._lane_locked(g) else ""
        text = "%d: %s %s %s%s" % (sel + 1, self._step_position(st), self._audio_label(p, 6),
                                   self._audio_value_text(g, 6), mark)
        k = self._audio_pot_lane()
        if k in WARP_LAYERS:
            return text + " %s %s" % (WARP_NAMES[k][:5], self._warp_text(k, g, 6))
        pot = self._lane_param(k)
        if pot is not None and k != _SHARED.lane_sel:
            set_ = (_SHARED.step_page * STEP_PAGE + g) in self._lane_read(k)["locks"]
            text += " %s %s%s" % (self._audio_label(pot, 5), self._audio_value_text(g, 5, k), "*" if set_ else "")
        return text
