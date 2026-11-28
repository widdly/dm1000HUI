# Custom mode: any parameters from any devices on the V-pots, 8 banks of 16, and assign mode.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class CustomMixin(object):
    def _custom_param(self, s):
        if self._unit is None or s is None:
            return None
        g = self._unit + s
        p = _SHARED.custom[16 * _SHARED.cust_bank + g] if 0 <= g < 16 else None
        if p is None:
            return None
        try:
            p.value                             # still in the set?
        except Exception:
            _SHARED.custom[16 * _SHARED.cust_bank + g] = None
            return None
        return p

    def _where(self, p):
        # (track name, device name) of a device parameter.
        dev = getattr(p, "canonical_parent", None)
        obj, track = dev, None
        for _ in range(8):
            obj = getattr(obj, "canonical_parent", None)
            if obj is None:
                break
            if type(obj).__name__ == "Track" or hasattr(obj, "arm") or hasattr(obj, "clip_slots"):
                track = obj
                break
        return self._name(track) if track is not None else "", self._name(dev) if dev is not None else ""

    def _custom_key(self, held):
        # Press: custom mode (from assign mode: back to playing it). Held on: assign mode.
        if held:
            if _SHARED.mode != MODE_CUSTOM:
                _SHARED.prev_mode = _SHARED.mode
                self._set_mode(MODE_CUSTOM)
            _SHARED.cust_assign = True
            _SHARED.cust_target = None
        elif _SHARED.cust_assign:
            _SHARED.cust_assign = False
        elif _SHARED.mode != MODE_CUSTOM:
            _SHARED.prev_mode = _SHARED.mode
            self._set_mode(MODE_CUSTOM)
        self._custom_refresh()

    def _custom_assign(self, p):
        g = _SHARED.cust_target
        if p is None:
            return
        if g is None:
            return
            return
        _SHARED.custom[16 * _SHARED.cust_bank + g] = p
        _SHARED.cust_assign = False             # done: back to playing the custom V-pots
        _SHARED.cust_target = None
        _SHARED.cust_last = g
        tr, dev = self._where(p)
        self._joy_message("V-pot %d = %s" % (g + 1, p.name), "%s: %s" % (tr, dev))
        self.log_message("DM1000HUI: V-pot %d = %s (%s: %s)" % (g + 1, p.name, tr, dev))
        self._custom_refresh()

    def _menu_params(self):
        return [q for q in (_SHARED.dev_params or []) if q is not None]

    def _custom_menu_turn(self, g, delta):
        # Assign mode: turning a V-pot picks it and opens the parameter menu of the device under
        # the blue hand; turning it again moves through the menu.
        params = self._menu_params()
        if g != _SHARED.cust_target:
            _SHARED.cust_target = g
            cur = _SHARED.custom[16 * _SHARED.cust_bank + g]
            _SHARED.cust_menu = params.index(cur) if cur in params else 0
        elif params:
            _SHARED.cust_menu = max(0, min(len(params) - 1, _SHARED.cust_menu + delta))
        _SHARED.overlay_until = 0.0
        for inst in list(_SHARED.instances):
            inst._send_names()

    def _custom_menu_push(self, g):
        # Assign mode: pushing the picked V-pot assigns the menu item (and ends assign mode).
        if g != _SHARED.cust_target:
            return
        params = self._menu_params()
        if params:
            self._custom_assign(params[max(0, min(len(params) - 1, _SHARED.cust_menu))])

    def _custom_bank(self, step):
        # Tab Scroll in custom mode: the previous / next bank of 16 custom V-pots.
        _SHARED.cust_bank = max(0, min(CUSTOM_BANKS - 1, _SHARED.cust_bank + step))
        _SHARED.cust_target = None
        base = 16 * _SHARED.cust_bank
        used = len([p for p in _SHARED.custom[base:base + 16] if p is not None])
        self._joy_message("Custom bank %d of %d" % (_SHARED.cust_bank + 1, CUSTOM_BANKS),
                          "%d V-pot%s assigned" % (used, "" if used == 1 else "s"))
        self._custom_refresh()

    def _custom_refresh(self):
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._send_all_leds()
                inst._send_names()
                for st in range(NUM_STRIPS):
                    inst._send_knob(st)

    def _custom_lines(self):
        if _SHARED.cust_assign:
            g = _SHARED.cust_target
            if g is None:
                return ("CUSTOM ASSIGN bank %d: turn a V-pot" % (_SHARED.cust_bank + 1),
                        "SEL clears an assigned V-pot")
            params = self._menu_params()
            if _SHARED.dev is None or not params:
                return ("V%d: no device selected" % (g + 1), "Select a device in Live (blue hand)")
            k = max(0, min(len(params) - 1, _SHARED.cust_menu))
            count = " %d/%d" % (k + 1, len(params))
            tr, dv = self._where(params[k])
            dv = dv or self._name(_SHARED.dev)
            head = "V%d> %s" % (g + 1, ("%s: %s" % (tr, dv)) if tr else dv)
            head = head[:40 - len(count)].ljust(40 - len(count)) + count
            prev = self._short(params[k - 1].name, 11).strip() if k > 0 else ""
            nxt = self._short(params[k + 1].name, 11).strip() if k + 1 < len(params) else ""
            cur = "[" + self._short(params[k].name, 14).strip() + "]"
            line = prev.rjust(12) + " " + cur.center(16) + " " + nxt.ljust(11)
            return (head, line[:40])
        g = _SHARED.cust_last
        p = _SHARED.custom[16 * _SHARED.cust_bank + g] if g is not None else None
        if p is None:
            return ("CUSTOM: turn a V-pot", "hold the custom key to assign V-pots")
        try:
            tr, dev = self._where(p)
            return ("V%d %s: %s" % (g + 1, tr, dev), "%s  %s" % (p.name, self._value_text(p)))
        except Exception:
            return ("", "")

    def _send_custom_led(self):
        # Custom key: lit in custom mode, flashing in custom assign mode.
        on = _SHARED.mode == MODE_CUSTOM
        if on and _SHARED.cust_assign:
            on = (self._tick // ON_FLASH_TICKS) % 2 == 0
        self._led_log = False
        self._send_led(CUSTOM_KEY[0], CUSTOM_KEY[1], on)
        self._led_log = True
