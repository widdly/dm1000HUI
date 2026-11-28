# Faders and V-pots: what each controls in each mode, flip, the fader scale (Live value <->
# dB <-> desk position) and the motor-fader echo handling.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .stepview import StepVelocity, StepRing, StepLane
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class StripsMixin(object):
    def _send_fader(self, s):
        t = self._track(s)
        p = self._fader_param(t, s)
        if p is None:                   # no track, or flip mode on a send the track does not have
            self._send_empty_fader(s)
            return
        v = self._to_raw(p)
        now = time.time()
        if (self._last_rx[s] is not None and now - self._rx_time[s] < 0.5 and
                abs(v - self._last_rx[s]) <= SAME_TOL):
            return                      # that is the value the surface just reported
        if self._last_tx[s] is not None and abs(v - self._last_tx[s]) < 8:
            return                      # no real change since we last sent
        if self._rx_clamp[s] is not None and now - self._rx_time[s] < 0.5:
            return                      # finger is past Live's range: return it once settled, not now
        self._last_send[s] = now
        self._last_tx[s] = v
        self._last_rx[s] = None
        self._rx_pending[s] = False
        self._ignore_until[s] = now + ECHO_WINDOW
        if DEBUG:
            self.log_message("%s TX fader %d %d (from Live)" % (self._tag, s, v))
        self._send_midi((0xB0, s, (v >> 7) & 0x7F))
        self._send_midi((0xB0, 0x20 + s, v & 0x7F))

    def _send_empty_fader(self, s):
        # No track behind this strip (deleted, or past the last track): park it at 0.
        if self._unit is None or self._last_tx[s] == 0:
            return
        now = time.time()
        self._last_send[s] = now
        self._last_tx[s] = 0
        self._last_rx[s] = None
        self._rx_pending[s] = False
        self._ignore_until[s] = now + ECHO_WINDOW
        if DEBUG:
            self.log_message("%s TX fader %d 0 (no track)" % (self._tag, s))
        self._send_midi((0xB0, s, 0))
        self._send_midi((0xB0, 0x20 + s, 0))

    def _echo_fader(self, s, why, force=False):
        # Confirm to the DM1000 the exact position it just reported. A HUI surface pulls a
        # fader back to the last host value if the host never confirms the move. The fader
        # is already there, so this causes no motion and opens no echo window.
        raw = self._last_rx[s]
        self._rx_pending[s] = False
        if (raw is not None and self._rx_clamp[s] is not None and why == "settled" and
                time.time() - self._rx_time[s] < 1.0):
            self._rx_pending[s] = True          # may still be held at the top: wait for release
            return
        if raw is not None and why != "mirror" and self._rx_clamp[s] is not None:
            raw = self._rx_clamp[s]             # desk went past Live's range (e.g. above +6 dB): bring it back
            self._rx_clamp[s] = None
            self._last_rx[s] = raw
        if raw is None or (self._last_tx[s] == raw and not force):
            return
        self._last_tx[s] = raw
        self._last_mirror[s] = time.time()
        if DEBUG:
            self.log_message("%s TX fader %d %d (%s)" % (self._tag, s, raw, why))
        self._send_midi((0xB0, s, (raw >> 7) & 0x7F))
        self._send_midi((0xB0, 0x20 + s, raw & 0x7F))

    def _param_changed(self, s):
        self._send_fader(s)
        self._send_knob(s)

    def _fader_param(self, t, s=None):
        # Normal: the fader is the track volume. Flip: it takes over what the V-pot controls.
        if _SHARED.mode == MODE_STEP:
            if s is None or self._unit is None:
                return None
            lane = self._lane_param(_SHARED.lane_sel)
            if lane is not None:                # a lock lane on the faders
                return StepLane(self, self._unit + s, lane) if self._step(self._unit + s) else None
            if self._audio_view():
                return None                     # (the audio view always has a lane on the faders)
            return StepVelocity(self, self._unit + s)
        if _SHARED.flip and _SHARED.mode not in PATCH_MODES:
            return self._mode_param(t, s)
        return t.mixer_device.volume if t is not None else None

    def _knob_param(self, t, s=None):
        if _SHARED.menu:
            return self._menu_ring(s) if s is not None and self._unit is not None else None
        if _SHARED.mode == MODE_STEP:
            return StepRing(self, self._unit + s) if s is not None and self._unit is not None else None
        if _SHARED.flip:
            return t.mixer_device.volume if t is not None else None
        return self._mode_param(t, s)

    def _knob_is_pan(self):
        return _SHARED.mode == MODE_PAN and not _SHARED.flip

    def _toggle_flip(self):
        # The DM1000 may send this key on both ports; only the first press in a short window counts.
        if time.time() - _SHARED.flip_time < FLIP_DEBOUNCE:
            return
        self._set_flip(not _SHARED.flip)

    def _set_flip(self, on):
        _SHARED.flip_time = time.time()
        _SHARED.flip = bool(on)
        self.log_message("DM1000HUI: flip %s (faders %s, V-pots %s)" % (
            "ON" if on else "off",
            "-> " + MODE_NAMES[_SHARED.mode] if on else "-> level",
            "-> level" if on else "-> " + MODE_NAMES[_SHARED.mode]))
        for inst in list(_SHARED.instances):
            inst._on_flip_changed()

    def _on_flip_changed(self):
        if self._unit is None:
            return
        self._last_rx = [None] * NUM_STRIPS
        for st in range(NUM_STRIPS):
            self._send_fader(st)
            self._send_knob(st)
        self._send_flip_led()

    def _send_flip_led(self):
        if self._unit == 0:
            self._send_led(FLIP_KEY[0], FLIP_KEY[1], _SHARED.flip)

    def _mode_param(self, t, s=None):
        # The parameter the V-pot controls on track t / strip s in the current mode (or None).
        mode = _SHARED.mode
        if mode == MODE_DEVICE:
            return self._dev_param(s) if s is not None else None
        if mode == MODE_CUSTOM:
            return self._custom_param(s)
        if mode == MODE_CLIP:
            return clip_params()[self._unit + s] if s is not None and self._unit is not None else None
        if t is None:
            return None
        if mode == MODE_PAN:
            return getattr(t.mixer_device, "panning", None)
        sends = _sends(t)
        return sends[mode] if 0 <= mode < len(sends) else None

    def _send_knob(self, s):
        # LED ring: pan uses the boost/cut style (centre-based), sends use the wrap style.
        t = self._track(s)
        if _SHARED.mode in PATCH_MODES and not _SHARED.menu:
            v = self._patch_ring(t)
        else:
            param = self._knob_param(t, s)
            v = self._ring_value(param, self._knob_is_pan())
        if self._knob_cache[s] == v:
            return
        self._knob_cache[s] = v
        self._send_midi((0xB0, 0x10 + s, v))

    def _ring_value(self, param, pan=False):
        # HUI ring: 0x10 = boost/cut (centre based), 0x20 = wrap (fills from the left).
        if param is None:
            return 0
        try:
            frac = (param.value - param.min) / (param.max - param.min)
        except Exception:
            return 0
        bipolar = pan or (param.min < 0 < param.max)
        return 0x10 * (1 if bipolar else 2) + int(round(max(0.0, min(1.0, frac)) * 10)) + 1

    def _turn_knob(self, t, delta, s=None):
        p = self._knob_param(t, s)
        if p is None:
            return
        if _SHARED.mode in (MODE_DEVICE, MODE_CUSTOM, MODE_CLIP) and not _SHARED.flip:
            if not self._turn_dev(p, delta):
                if _SHARED.mode == MODE_DEVICE:
                    self._show_group_of(s)
                elif _SHARED.mode == MODE_CLIP:
                    self._show_clip_group(self._unit + s)
                else:
                    _SHARED.cust_last = self._unit + s
            return
        step = (PAN_STEP if self._knob_is_pan() else SEND_STEP) * (FINE if _SHARED.alt else 1.0)
        p.value = max(p.min, min(p.max, p.value + delta * step))

    def _reset_knob(self, t, s=None):
        p = self._knob_param(t, s)
        if p is None:
            return
        default = getattr(p, "default_value", None)
        if default is None and isinstance(p, ClipParam):
            return                              # clip switches / actions have no default
        if default is None:
            default = 0.0 if self._knob_is_pan() else p.min
        p.value = default

    def _reset_fader(self, t, s=None):
        p = self._fader_param(t, s)
        if p is None:
            return
        default = getattr(p, "default_value", None)
        if default is None and isinstance(p, ClipParam):
            return                              # clip switches / actions have no default
        if default is None:
            default = 0.0 if p.min < 0 else (p.min if _SHARED.flip else 0.85)   # pan centre / 0 dB
        p.value = default

    def _curve(self, p):
        # Live's dB for CURVE_POINTS+1 evenly spaced values of a volume-type parameter, read once
        # from Live itself (str_for_value). Track volume and sends have different curves.
        kind = self._db_kind(p)            # e.g. "6.0 db" for track volume, "0.0 db" for sends
        curve = _SHARED.curves.get(kind)
        if curve is None:
            curve = []
            try:
                for i in range(CURVE_POINTS + 1):
                    x = p.min + (p.max - p.min) * i / float(CURVE_POINTS)
                    txt = p.str_for_value(x).lower().replace("db", "").strip()
                    curve.append(-150.0 if "inf" in txt else float(txt))
            except Exception:
                curve = None
            if not curve or any(b < a for a, b in zip(curve, curve[1:])):
                curve = None                # not a dB parameter (or unreadable): stay linear
            _SHARED.curves[kind] = curve or []
            self.log_message("DM1000HUI: %s curve %s" % (kind, "read: %.1f .. %.1f dB" % (curve[1], curve[-1])
                                                       if curve else "unavailable, linear"))
        return curve or None

    def _db_kind(self, p):
        # Text Live shows for the parameter's maximum; identifies the curve, or None if not in dB.
        try:
            txt = p.str_for_value(p.max).lower()
        except Exception:
            return None
        return txt if "db" in txt else None

    def _is_db(self, p):
        return p is not None and self._db_kind(p) is not None

    def _to_raw(self, p, value=None):
        frac = ((p.value if value is None else value) - p.min) / (p.max - p.min)
        curve = self._curve(p) if self._is_db(p) and not self._fader_is_device() else None
        if not curve:
            return int(round(frac * 16383))
        x = max(0.0, min(1.0, frac)) * CURVE_POINTS
        i = min(CURVE_POINTS - 1, int(x))
        db = curve[i] + (curve[i + 1] - curve[i]) * (x - i)
        if frac <= 0.0:
            return 0
        return self._db_to_raw(db)

    def _fader_is_device(self):
        return _SHARED.flip and _SHARED.mode in (MODE_DEVICE, MODE_CUSTOM, MODE_CLIP)

    def _from_raw(self, p, raw):
        curve = self._curve(p) if self._is_db(p) and not self._fader_is_device() else None
        if not curve:
            return p.min + (raw / 16383.0) * (p.max - p.min)
        if raw <= 0:
            return p.min
        db = self._raw_to_db(raw)
        if db >= curve[-1]:
            return p.max                    # desk above Live's maximum (+6 dB): clamp
        if db <= curve[0]:
            return p.min
        lo, hi = 0, CURVE_POINTS
        while hi - lo > 1:                  # curve rises with the value: binary search
            mid = (lo + hi) // 2
            if curve[mid] <= db:
                lo = mid
            else:
                hi = mid
        span = curve[hi] - curve[lo]
        x = lo + ((db - curve[lo]) / span if span > 0 else 0.0)
        return p.min + (p.max - p.min) * x / CURVE_POINTS

    def _db_to_raw(self, db):
        if db <= TAPER_DB[0]:
            return 0
        if db >= TAPER_DB[-1]:
            return TAPER_RAW[-1]
        i = 1
        while db > TAPER_DB[i]:
            i += 1
        f = (db - TAPER_DB[i - 1]) / (TAPER_DB[i] - TAPER_DB[i - 1])
        return int(round(TAPER_RAW[i - 1] + f * (TAPER_RAW[i] - TAPER_RAW[i - 1])))

    def _raw_to_db(self, raw):
        if raw >= TAPER_RAW[-1]:
            return TAPER_DB[-1]
        i = 1
        while raw > TAPER_RAW[i]:
            i += 1
        f = (raw - TAPER_RAW[i - 1]) / float(TAPER_RAW[i] - TAPER_RAW[i - 1])
        return TAPER_DB[i - 1] + f * (TAPER_DB[i] - TAPER_DB[i - 1])

    def _quiet(self, s):
        # True if strip s is within the window after we moved it (motor echo). Any
        # report arriving inside the window extends it until the fader has settled.
        now = time.time()
        if now >= self._ignore_until[s]:
            return False
        if now - self._last_send[s] < ECHO_MAX:
            self._ignore_until[s] = min(max(self._ignore_until[s], now + SETTLE),
                                        self._last_send[s] + ECHO_MAX)
        return True

    def _accept_fader(self, s):
        return not self._quiet(s)

    def _live_db(self, value):
        # Live's fader/meter value (0..1) -> dB, using Live's own scale where it can be read.
        curve = _SHARED.curve
        if curve is None:
            curve = []
            try:
                p = self.song().master_track.mixer_device.volume
                for i in range(101):
                    txt = p.str_for_value(i / 100.0).lower().replace("db", "").strip()
                    curve.append(-120.0 if "inf" in txt else float(txt))
            except Exception:
                curve = []
            if len(curve) != 101:           # fallback: roughly Live's shape
                curve = [(-120.0 if i == 0 else (40.0 * math.log10(i / 85.0) if i < 85
                                                else (i - 85) / 15.0 * 6.0)) for i in range(101)]
            _SHARED.curve = curve
        x = max(0.0, min(1.0, value)) * 100.0
        i = min(99, int(x))
        return curve[i] + (curve[i + 1] - curve[i]) * (x - i)

    def _stepped(self, p):
        # Moves in whole steps? Switches and lists say so (is_quantized). Some knobs, such as
        # Analog's Octave (-3..3), are not marked but only take whole numbers: Live rounds a small
        # change straight back. Spot them by Live's own text: a value halfway between two whole
        # numbers reads the same as one of them. Cached per parameter.
        if p is None:
            return False
        if getattr(p, "is_quantized", False):
            return True
        cache = _SHARED.stepped
        try:
            key = (p.canonical_parent.class_name, p.name, p.min, p.max)
        except Exception:
            key = None
        if key in cache:
            return cache[key]
        result = False
        try:
            lo, hi = p.min, p.max
            if abs(lo - round(lo)) < 1e-9 and abs(hi - round(hi)) < 1e-9 and 2 <= hi - lo <= 48:
                a = lo + int((hi - lo) // 2)
                mid, s0, s1 = p.str_for_value(a + 0.5), p.str_for_value(a), p.str_for_value(a + 1)
                result = s0 != s1 and mid in (s0, s1)
        except Exception:
            result = False
        if key is not None:
            cache[key] = result
        return result

    def _set_mode(self, mode):
        self._browse_stop()
        left_step = _SHARED.mode == MODE_STEP and mode != MODE_STEP
        _SHARED.new_clip = None                 # INSERT's clip-length menu
        if mode != MODE_CLIP and _SHARED.launcher:
            _SHARED.launcher = False
            for inst in list(_SHARED.instances):
                inst._show_red_box()            # back to one row
        if mode != MODE_CUSTOM:
            _SHARED.cust_assign = False
        if _SHARED.mode != mode:
            self.log_message("DM1000HUI: V-pot mode -> %s" % MODE_NAMES[mode])
        _SHARED.mode = mode
        if left_step:
            self._step_left()                   # (after the mode change: flip comes back on levels)
        for inst in list(_SHARED.instances):
            inst._on_mode_changed()
            if left_step and inst._unit is not None:
                # the faders and strip LEDs showed steps: send the mixer's values again
                inst._last_tx = [None] * NUM_STRIPS
                inst._last_rx = [None] * NUM_STRIPS
                for st in range(NUM_STRIPS):
                    inst._send_fader(st)
                inst._send_all_leds()

    def _on_mode_changed(self):
        if self._unit is None:
            return
        if _SHARED.flip:                    # the faders follow the selected parameter too
            self._last_rx = [None] * NUM_STRIPS
        for st in range(NUM_STRIPS):
            if _SHARED.flip:
                self._send_fader(st)
            self._send_knob(st)
        self._send_mode_leds()
        self._send_names()
