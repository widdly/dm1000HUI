# Device mode: the blue hand, device pages, ROUTING slots, Live's Lock to Control Surface,
# rack chains and the Insert-page keys (INSERT / ASSIGN / COMPARE / BYPASS / SELECT 1-4).
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class DeviceMixin(object):
    def _selected_device(self):
        try:
            return self.song().view.selected_track.view.selected_device
        except Exception:
            return None

    def _device_params(self, dev):
        # Live's own banks of 8 (racks: the macros), padded with None so the positions line
        # up; plug-ins and unknown devices: all parameters but 'Device On'.
        if dev is None:
            return []
        params = []
        names = []
        try:
            from _Generic.Devices import parameter_banks, parameter_bank_names
            names = list(parameter_bank_names(dev))
        except Exception:
            names = []
        _SHARED.dev_bank_names = names
        try:
            from _Generic.Devices import parameter_banks
            for bank in parameter_banks(dev):
                params.extend(list(bank) + [None] * (8 - len(bank)))
        except Exception:
            params = []
        if not any(p is not None for p in params):
            try:
                params = list(dev.parameters)[1:]
            except Exception:
                params = []
        while params and params[-1] is None:
            params.pop()
        return params

    def _live_lock(self):
        # The device locked with Live's menu, if it still exists.
        dev = _SHARED.live_lock
        if dev is None:
            return None
        try:
            dev.name
            return dev
        except Exception:
            _SHARED.live_lock = None
            return None

    def _locked_block(self, key):
        # A key that would move the desk off the device locked in Live. First press: show why
        # nothing happens (True = blocked). The same key again within LOCK_AGAIN: release the
        # lock and return False so the key does its normal job.
        dev = self._live_lock()
        if dev is None:
            return False
        now = time.time()
        pend = _SHARED.lock_again
        if pend and pend[0] == key and now - pend[1] <= LOCK_AGAIN:
            _SHARED.lock_again = None
            self._release_lock(dev, select=(key != "direct"))
            return False
        _SHARED.lock_again = (key, now)
        what = {"inc": "[INC] again: unlock + next device",
                "dec": "[DEC] again: unlock + previous device",
                "tab+": "Tab again: unlock + next device",
                "tab-": "Tab again: unlock + previous device",
                "direct": "[DIRECT] again: unlock, follow Live"}.get(key, "Same key again: unlock")
        self._joy_message("Locked to %s in Live" % self._name(dev), what)
        return True

    def _release_lock(self, dev, select=True):
        # Ask Live to drop its "Lock to Control Surface" (only the instance with the device
        # component can), and stop following it at once. select=True: the unlocked device
        # becomes Live's selection, so INC / DEC / Tab carry on from it.
        owner = [i for i in _SHARED.instances if getattr(i, "_devc", None) is not None]
        try:
            (owner[0] if owner else self).toggle_lock()
        except Exception as e:
            self.log_message("DM1000HUI: unlock failed: %s" % e)
        _SHARED.live_lock = None
        self.log_message("DM1000HUI: unlocked from the desk (%s)" % self._name(dev))
        if select:
            try:
                self.song().view.select_device(dev)
            except Exception:
                pass
        self._joy_message("Unlocked %s" % self._name(dev), "")

    def _poll_device(self):
        # The blue hand follows (in this order) the active ROUTING slot, the device locked with
        # Live's "Lock to Control Surface", or the device selected in Live; keep it appointed
        # and pick up changes to the device or to its parameter list.
        sel = self._slot_device(_SHARED.active_slot) if _SHARED.active_slot is not None else None
        if sel is None:
            _SHARED.active_slot = None          # slot emptied or its device deleted: free hand
            sel = self._live_lock() or self._selected_device()
        song = self.song()
        try:
            if sel is not None and song.appointed_device != sel:
                song.appointed_device = sel
        except Exception as e:
            if not _SHARED.appoint_log:
                _SHARED.appoint_log = True
                self.log_message("DM1000HUI: cannot set the blue hand directly (%s)" % e)
        if self._devc is not None:
            try:
                self._devc.set_device(sel)
            except Exception:
                pass
        if sel != _SHARED.dev:
            _SHARED.dev = sel
            _SHARED.dev_params = self._device_params(sel)
            n = len(_SHARED.dev_params)
            _SHARED.lcd_group = (n - 1) // 4 if (_SHARED.dev_land == "last" and n) else 0
            _SHARED.dev_land = None
            self._device_overlay()
            if _SHARED.joy_map and _SHARED.joy_map[0][0] != sel:     # joystick still on another device
                ldev, px, py = _SHARED.joy_map[0]
                _SHARED.overlay = (_SHARED.overlay[0], "Joystick: %s %s/%s" % (
                    self._name(ldev), self._name(px), self._name(py)))
            self.log_message("DM1000HUI: device -> %s (%d parameters)" %
                             (self._name(sel), len(_SHARED.dev_params)))
            for inst in list(_SHARED.instances):
                inst._on_device_changed()
        elif self._tick % 10 == 0 and sel is not None:
            params = self._device_params(sel)
            if params != _SHARED.dev_params:           # (e.g. a plug-in's parameter list changed)
                _SHARED.dev_params = params
                for inst in list(_SHARED.instances):
                    inst._on_device_changed()

    def _dev_page(self):
        return _SHARED.lcd_group * 4 // DEV_PAGE

    def _dev_param(self, s):
        if self._unit is None or s is None:
            return None
        idx = self._dev_page() * DEV_PAGE + self._unit + s
        params = _SHARED.dev_params
        return params[idx] if 0 <= idx < len(params) else None

    def _on_device_changed(self):
        if self._unit is None:
            return
        self._send_mode_leds()
        if _SHARED.mode == MODE_DEVICE:
            for st in range(NUM_STRIPS):
                self._send_knob(st)
                if _SHARED.flip:
                    self._send_fader(st)
            self._send_names()

    def _turn_dev(self, p, delta):
        if self._joy_learn_param(p):
            return True                     # assigning the joystick: this knob is picked, not turned
        if p is None or not getattr(p, "is_enabled", True):
            return
        if self._is_frozen(p._clip() if isinstance(p, ClipParam) else p):
            self._frozen_message()              # Live does not let a frozen track be edited
            return
        if isinstance(p, ClipParam):            # clip settings have their own steps
            try:
                clicks = max(1, int(abs(delta)) // 8) * (1 if delta > 0 else -1)
                self._undo_touch(("clip", p.key))      # one undo step per gesture
                p.step(clicks, _SHARED.alt)
            except Exception as e:
                self.log_message("DM1000HUI: clip change failed: %s" % e)
            return
        try:
            if self._stepped(p):
                v = p.value + (1 if delta > 0 else -1)
            else:
                v = p.value + delta * DEV_STEP * (FINE if _SHARED.alt else 1.0) * (p.max - p.min)
            p.value = max(p.min, min(p.max, v))
        except Exception:
            pass

    def _show_group_of(self, s):
        # The display and its 4 knobs follow the last V-pot used (in groups of 4).
        if s is None or self._unit is None:
            return
        g = self._dev_page() * (DEV_PAGE // 4) + (self._unit + s) // 4
        if g != _SHARED.lcd_group:
            _SHARED.lcd_group = g
            _SHARED.overlay_until = 0.0

    def _move_lcd_group(self, step):
        # Tab left / right: 4 parameters at a time; before the first group or after the last
        # one it moves to the previous / next device on the track (landing on its last /
        # first group).
        n = len(_SHARED.dev_params)
        last = (n - 1) // 4 if n else 0
        g = _SHARED.lcd_group + step
        if n == 0 or g < 0 or g > last:
            if _SHARED.active_slot is None and self._locked_block("tab+" if step > 0 else "tab-"):
                return                          # Live's lock holds the blue hand
            self._step_device(-1 if step < 0 else 1)
            return
        page = self._dev_page()
        _SHARED.lcd_group = g
        if self._dev_page() != page:                    # crossed into another page of 16
            self._device_overlay()
            for inst in list(_SHARED.instances):
                inst._on_device_changed()
        else:
            _SHARED.overlay_until = 0.0

    def _step_device(self, step, land_last=None):
        self._leave_slot()
        song = self.song()
        cur = self._selected_device()
        devices = self._siblings(cur)
        if not devices or cur not in devices:
            return
        i = devices.index(cur) + step
        if 0 <= i < len(devices):
            if land_last is None:
                land_last = step < 0
            _SHARED.dev_land = "last" if land_last else None
            song.view.select_device(devices[i])

    def _siblings(self, dev):
        # The devices in the chain `dev` sits in: its track's, or a rack chain's when inside a rack.
        if dev is None:
            return []
        try:
            return list(dev.canonical_parent.devices)
        except Exception:
            try:
                return list(self.song().view.selected_track.devices)
            except Exception:
                return []

    def _end_device(self, last):
        # ALT/FINE + [INC] / [DEC]: the last / first device in the chain.
        self._leave_slot()
        cur = self._selected_device()
        devices = self._siblings(cur)
        if devices:
            self.song().view.select_device(devices[-1] if last else devices[0])

    def _chain_step(self, step):
        # OPTION/ALL + [INC] / [DEC] inside a rack: the first device of the next / previous chain.
        self._leave_slot()
        dev = self._selected_device()
        parent = getattr(dev, "canonical_parent", None)
        rack = getattr(parent, "canonical_parent", None)
        if dev is None or parent is None or self._track_of(parent) is parent or \
                not getattr(rack, "can_have_chains", False):
            self._joy_message("Not inside a rack", "step in with [EFFECT] first")
            return
        try:
            chains = list(rack.chains)
            j = max(0, min(len(chains) - 1, chains.index(parent) + step))
            if j == chains.index(parent):
                self._joy_message("%s chain of %s" % ("Last" if step > 0 else "First", rack.name), "")
                return
            if not len(chains[j].devices):
                self._joy_message("Chain %d/%d: %s is empty" % (j + 1, len(chains), chains[j].name), "")
                return
            _SHARED.chain_note = ("Chain %d/%d: %s" % (j + 1, len(chains), chains[j].name),
                                              time.time() + 1.0)   # shown with the device's name
            self.song().view.select_device(chains[j].devices[0])
        except Exception as e:
            self.log_message("DM1000HUI: chain step failed: %s" % e)

    def _rack_step(self):
        # Short [EFFECT]: on a rack, step into its first chain's first device; inside a rack,
        # step back out to the rack. The desk follows (free hand).
        self._leave_slot()
        dev = self._selected_device()
        if dev is None:
            return
        target = None
        try:
            if getattr(dev, "can_have_chains", False) and len(dev.chains) and len(dev.chains[0].devices):
                target = dev.chains[0].devices[0]
            else:
                parent = dev.canonical_parent           # a chain inside a rack?
                if not hasattr(parent, "mixer_device") or not hasattr(parent, "arm"):
                    rack = getattr(parent, "canonical_parent", None)
                    if rack is not None and getattr(rack, "can_have_chains", False):
                        target = rack
        except Exception as e:
            self.log_message("DM1000HUI: rack step failed: %s" % e)
        if target is None:
            self._joy_message("%s: not a rack" % self._name(dev), "hold [EFFECT] to hot-swap it")
            return
        self.song().view.select_device(target)
        self.log_message("DM1000HUI: rack step -> %s" % self._name(target))

    def _device_overlay(self):
        if _SHARED.browse is not None or time.time() < _SHARED.browse_quiet:
            return                              # loading from the browser: keep the list / message
        dev = _SHARED.dev
        if dev is None:
            _SHARED.overlay = ("No device selected", "Select a device in Live (blue hand)")
        else:
            n = len(_SHARED.dev_params)
            pages = max(1, (n + DEV_PAGE - 1) // DEV_PAGE)
            first = self._dev_page() * DEV_PAGE
            try:
                owner = self._track_of(dev) if dev == self._live_lock() else None
                track = (owner or self.song().view.selected_track).name
            except Exception:
                track = ""
            chain = self._siblings(dev)
            where = " (%d/%d)" % (chain.index(dev) + 1, len(chain)) if dev in chain and len(chain) > 1 else ""
            bank_names = [b for b in _SHARED.dev_bank_names[self._dev_page() * 2:self._dev_page() * 2 + 2] if b]
            second = ("Page %d/%d: %s" % (self._dev_page() + 1, pages, " / ".join(bank_names))
                      if bank_names else
                      "Page %d/%d  params %d-%d of %d" % (self._dev_page() + 1, pages, first + 1,
                                                          min(n, first + DEV_PAGE), n))
            note = _SHARED.chain_note
            if note and time.time() < note[1]:
                second = note[0]
            if dev == self._live_lock() and _SHARED.active_slot is None:
                second = "Locked: " + second
            if self._is_frozen(dev):
                second = "Frozen track: unfreeze it in Live to edit"
            _SHARED.overlay = ("%s: %s%s" % (track, dev.name, where), second[:40])
        _SHARED.overlay_until = time.time() + OVERLAY_TIME

    def _dead_device(self, e):
        # A device / parameter that is gone (deleted, or from a previous Set): forget it; the
        # next poll picks up what is selected in Live now.
        if time.time() - _SHARED.dead_log > 5.0:
            _SHARED.dead_log = time.time()
            self.log_message("DM1000HUI: stale device data dropped (%s)" % str(e).split("\n")[0][:80])
        _SHARED.dev = None
        _SHARED.dev_params = []
        _SHARED.lcd_group = 0
        _SHARED.live_lock = None

    def _slot_device(self, k):
        dev = _SHARED.slots[k] if k is not None and 0 <= k < 8 else None
        if dev is None:
            return None
        try:
            dev.name                        # still in the set?
        except Exception:
            _SHARED.slots[k] = None
            self.log_message("DM1000HUI: slot %d released (its device is gone)" % (k + 1))
            return None
        return dev

    def _route_press(self, k, held):
        # Routing button k+1. Empty slot: lock the device selected in Live into it and switch to
        # it. Filled slot: switch to it. Held >= SLOT_HOLD: clear it. Switching also puts the
        # V-pots in device mode.
        self._browse_stop()
        dev = self._slot_device(k)
        if self._edit_mod() and not held:
            if dev is not None:
                self._device_edit(self._edit_mod(), dev)     # Delete held: the slot's device
            return
        if held:
            if dev is not None:
                _SHARED.slots[k] = None
                if _SHARED.active_slot == k:
                    _SHARED.active_slot = None
                self.log_message("DM1000HUI: slot %d cleared" % (k + 1))
                self._joy_message("Slot %d cleared" % (k + 1), "")
            return
        if dev is None:
            sel = self._selected_device()
            if sel is None:
                self._joy_message("Slot %d: no device selected" % (k + 1), "select a device in Live first")
                return
            _SHARED.slots = [None if d == sel else d for d in _SHARED.slots]   # one slot per device
            _SHARED.slots[k] = sel
            self.log_message("DM1000HUI: slot %d locked to %s" % (k + 1, self._name(sel)))
        _SHARED.active_slot = k
        self._enter_device_mode()

    def _free_hand(self):
        # DIRECT: the desk follows the device selected in Live again (or Live's lock, if set).
        self._browse_stop()
        _SHARED.active_slot = None
        self._enter_device_mode()
        self._locked_block("direct")            # locked: say so; pressed again in time: unlock

    def _enter_device_mode(self):
        if _SHARED.mode != MODE_DEVICE:
            _SHARED.prev_mode = _SHARED.mode
            self._set_mode(MODE_DEVICE)

    def _leave_slot(self):
        # Device navigation (INC / DEC / EFFECT / Tab past the end) works from the device the desk
        # shows: if a slot is active, select that device in Live and continue in free hand.
        k = _SHARED.active_slot
        if k is None:
            return
        dev = self._slot_device(k)
        _SHARED.active_slot = None
        if dev is not None:
            try:
                self.song().view.select_device(dev)
            except Exception:
                pass

    def _route_dirty(self, i):
        state = getattr(self, "_route_led_state", None)
        if state is not None:
            state[i] = None                 # the desk may change it itself: resend

    def _update_route_leds(self):
        # Active slot lit, filled slots blink, empty dark; DIRECT lit in free hand.
        blink = (self._tick // SLOT_BLINK_TICKS) % 2 == 0
        want = []
        if _SHARED.mode == MODE_STEP:
            want = self._lane_route_leds()      # step editor: the lock lanes
        for i in range(8 if not want else 0):
            if _SHARED.active_slot == i and self._slot_device(i) is not None:
                want.append(True)
            else:
                want.append(blink if _SHARED.slots[i] is not None else False)
        if len(want) == 8:
            want.append(_SHARED.mode == MODE_DEVICE and _SHARED.active_slot is None)
        state = getattr(self, "_route_led_state", None)
        wire = ROUTE_N + (ROUTE_DIRECT,)
        for i in range(9):
            if state is None or state[i] != want[i]:
                self._send_midi((0xB0 + JOY_CHANNEL, 0x00 if want[i] else 0x01, wire[i]))
        self._route_led_state = want

    def _is_on(self, p):
        # Indicator under an LCD knob: lit for a switch-type parameter that is on.
        try:
            return p is not None and getattr(p, "is_quantized", False) and p.value > p.min
        except Exception:
            return False

    def _dev_on(self):
        try:
            return _SHARED.dev.parameters[0].value > 0
        except Exception:
            return True

    def _param_edit_key(self, port):
        # The Insert-page controls. SELECT 1-4 (ENTER boxes under the knobs): a switch-type
        # parameter steps to its next value; any other goes back to its default.
        # BYPASS: switch the device off / on.
        name = {PE_INSERT: "INSERT/PARAM", PE_ASSIGN: "ASSIGN", PE_BYPASS: "BYPASS",
                PE_COMPARE: "COMPARE"}.get(port, "SELECT %d" % (port - PE_SEL1 + 1))
        self.log_message("DM1000HUI: param edit key %s (zone 1C port %d)" % (name, port))
        if _SHARED.menu and PE_SEL1 <= port < PE_SEL1 + 4:
            self._menu_enter(port - PE_SEL1)    # the [F1] menu: run / flip the item over the key
            return
        if _SHARED.mode == MODE_STEP:           # step editor: only INSERT on an empty slot (a new clip)
            if port == PE_INSERT and self._step_clip() is None:
                if _SHARED.new_clip is not None:
                    _SHARED.new_clip = None     # INSERT again: cancel
                else:
                    self._new_clip_open()
            return
        if _SHARED.mode == MODE_CLIP and port in (PE_ASSIGN, PE_INSERT, PE_COMPARE, PE_BYPASS):
            self._clip_edit_key(port)
        elif port in (PE_ASSIGN, PE_INSERT, PE_COMPARE):
            # ASSIGN: find a device / preset to replace it (loads on push). COMPARE: step through
            # presets, each loading as you stop on it. INSERT: add a device after it. Again: done.
            key = {PE_ASSIGN: "assign", PE_INSERT: "insert", PE_COMPARE: "compare"}[port]
            br = _SHARED.browse
            self._browse_stop()
            if br is None or br.get("key") != key:
                self._browse_start("insert" if key == "insert" else "swap", key)
        elif PE_SEL1 <= port < PE_SEL1 + 4 and _SHARED.mode == MODE_CLIP:
            self._clip_push(self._lcd_params()[port - PE_SEL1])
        elif PE_SEL1 <= port < PE_SEL1 + 4:
            p = self._lcd_params()[port - PE_SEL1]
            if p is None or not getattr(p, "is_enabled", True):
                return
            try:
                if getattr(p, "is_quantized", False):
                    p.value = p.min if p.value >= p.max else p.value + 1
                else:
                    d = getattr(p, "default_value", None)
                    p.value = d if d is not None else p.min
            except Exception:
                pass
        elif port == PE_BYPASS and _SHARED.dev is not None:
            try:
                on = _SHARED.dev.parameters[0]
                on.value = on.min if on.value > on.min else on.max
            except Exception:
                pass
