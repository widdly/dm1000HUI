# The joystick as an X/Y pad for two parameters (assigned with OPTION + F1).
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class JoystickMixin(object):
    def _joystick(self, cc, val):
        # Absolute position 1..127 (centre ~64). BE 00 / BE 01 arrive alongside: ignored.
        if cc == 0x02:
            last = getattr(self, "_joy_x", 64)
            if val == 1 and last > JOY_X_FILLER:
                return                      # filler sent with a Y move, not a real X position
            self._joy_x = val
        if cc in (0x02, 0x03):
            pair = self._joy_pair()
            if pair is not None:
                if _SHARED.joy_on:
                    frac = max(0.0, min(1.0, (val - 1) / 126.0))
                    if cc == 0x03 and JOY_Y_INVERT:
                        frac = 1.0 - frac
                    self._set_frac(pair[0] if cc == 0x02 else pair[1], frac)
                return
        target = JOY_X if cc == 0x02 else (JOY_Y if cc == 0x03 else None)
        if not target:
            return
        frac = max(0.0, min(1.0, (val - 1) / 126.0))
        for t in self._selection():
            if t is None:
                continue
            p = None
            if target == "pan":
                p = getattr(t.mixer_device, "panning", None)
                if p is not None and abs(frac - 0.5) < 0.008:
                    frac = 0.5                  # snap to centre
            elif target == "volume":
                p = t.mixer_device.volume
            elif target.startswith("send "):
                k = "ABCDE".find(target[-1].upper())
                sends = _sends(t)
                p = sends[k] if 0 <= k < len(sends) else None
            if p is not None:
                v = p.min + frac * (p.max - p.min)
                if cc == 0x03 and target == "pan":
                    v = p.max - (v - p.min)     # (not used by default) forward = left
                if abs(p.value - v) > 1e-6:
                    p.value = v

    def _joy_pair(self):
        # The locked pair (whatever device is selected now), or None. A pair whose device was
        # deleted is dropped.
        if not _SHARED.joy_map:
            return None
        dev, px, py = _SHARED.joy_map[0]
        try:
            px.value, py.value
        except Exception:
            _SHARED.joy_map = []
            self.log_message("DM1000HUI: joystick released (its device is gone)")
            return None
        return px, py

    def _set_frac(self, p, frac):
        if p is None or not getattr(p, "is_enabled", True):
            return
        try:
            v = p.min + frac * (p.max - p.min)
            if self._stepped(p):
                v = round(v)
            if abs(p.value - v) > 1e-6:
                p.value = v
        except Exception:
            pass

    def _joy_assign_key(self):
        # OPTION + F1: release the locked pair; or start (or cancel) assigning the next two knobs turned.
        if _SHARED.joy_learn is not None:
            _SHARED.joy_learn = None
            self._joy_message("Joystick assign cancelled", "")
        elif _SHARED.joy_map:
            _SHARED.joy_map = []
            self.log_message("DM1000HUI: joystick released")
            self._joy_message("Joystick released", "OPTION + F1: assign two knobs")
            for inst in list(_SHARED.instances):
                inst._send_mode_leds()
        elif _SHARED.dev is None:
            self._joy_message("Joystick assign: no device selected", "select a device in Live first")
        else:
            _SHARED.joy_learn = []
            self.log_message("DM1000HUI: joystick assign: waiting for two knobs")

    def _joy_learn_param(self, p):
        # Called with the parameter of each knob turned while assigning. True = consumed.
        if _SHARED.joy_learn is None or p is None:
            return False
        if p in _SHARED.joy_learn:
            return True                     # the same knob again: wait for a different one
        _SHARED.joy_learn.append(p)
        if len(_SHARED.joy_learn) == 2:
            px, py = _SHARED.joy_learn
            _SHARED.joy_learn = None
            _SHARED.joy_map = [(_SHARED.dev, px, py)]     # one locked pair
            _SHARED.joy_on = True
            self.log_message("DM1000HUI: joystick X = %s, Y = %s on %s" %
                             (self._name(px), self._name(py), self._name(_SHARED.dev)))
            self._joy_message("Joystick  X: %s" % self._name(px), "          Y: %s" % self._name(py))
            for inst in list(_SHARED.instances):
                inst._send_mode_leds()
        return True
