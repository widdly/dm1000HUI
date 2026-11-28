# Everything sent to the desk apart from faders and rings: LEDs, meters, strip names, the
# 2x40 display, the counter, the full resend, and the offline message on shutdown.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


def _ascii(text):
    # SysEx data bytes must stay below 128: anything outside printable ASCII (an accented name
    # in Live) is shown as "?".
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in text)


class SurfaceMixin(object):
    def _send_led(self, zone, port, on):
        on = bool(on)
        key = (zone, port)
        if self._led_state.get(key) == on:
            return                              # only send changes
        self._led_state[key] = on
        if DEBUG and self._led_log:
            what = PORT_NAMES.get(port, "port %d" % port) if zone < NUM_STRIPS else "port %d" % port
            self.log_message("%s TX led zone %02X %s %s" % (self._tag, zone, what, "on" if on else "off"))
        self._send_midi((0xB0, 0x0C, zone))
        self._send_midi((0xB0, 0x2C, (0x40 if on else 0x00) | port))

    def _schedule_resync(self, keys, glob=False):
        # The DM1000 may change a button's LED itself when it is pressed. Put the host's
        # state back shortly after, and again a bit later, for just those LEDs.
        # glob=True: global LEDs, which only the first-port instance sends.
        inst = self
        if glob:
            inst = ([i for i in _SHARED.instances if i._unit == 0] or [self])[0]
        for key in keys:
            inst._key_resync[key] = [inst._tick + 1, inst._tick + 4]

    def _resync_leds(self, keys):
        for key in keys:
            self._led_state.pop(key, None)       # forget only these; everything else stays cached
        self._led_log = False
        self._send_all_leds()                    # sends nothing for LEDs still cached
        self._send_transport()
        self._led_log = True

    def _send_mode_leds(self):
        if self._unit != 0:                 # global LEDs go out on the first port only
            return
        for port in range(8):
            self._send_led(ZONE_ASSIGN, port, ASSIGN_MODES.get(port) == _SHARED.mode)
        self._send_led(CLIP_KEY[0], CLIP_KEY[1], _SHARED.mode == MODE_CLIP)
        self._send_led(ZONE_WHEEL, WHEEL_SCRUB, _SHARED.wheel == "scrub")
        self._send_led(ZONE_WHEEL, WHEEL_SHUTTLE, _SHARED.wheel == "shuttle")

    def _send_leds(self, s):
        if _SHARED.mode == MODE_STEP:
            self._step_leds(s)
            return
        if self._launch_on():
            self._launch_leds(s)
            return
        t = self._track(s)
        if _SHARED.cust_assign:                 # custom assign mode: SEL lit on assigned V-pots
            self._send_led(s, P_SELECT, self._custom_param(s) is not None)
        else:
            self._send_led(s, P_SELECT, t is not None and t in self._selection())
        self._send_led(s, P_MUTE, self._on_led_state(t))
        self._send_led(s, P_SOLO, t is not None and _flag(t, "solo"))
        self._send_led(s, P_REC, t is not None and _flag(t, "can_be_armed") and _flag(t, "arm"))

    def _on_led_state(self, t):
        # [ON]: muted tracks as usual; armed tracks that are not muted flash.
        if t is None:
            return False
        if _flag(t, "mute"):
            return True
        if _flag(t, "can_be_armed") and _flag(t, "arm"):
            return (self._tick // ON_FLASH_TICKS) % 2 == 0
        return False

    def _flash_on_leds(self):
        if _SHARED.mode == MODE_STEP or self._launch_on():
            return                              # the editor / launcher use [ON] themselves
        self._led_log = False                   # keep the flashing out of the log
        flashing = getattr(self, "_on_flashing", set())
        now = set()
        for s in range(NUM_STRIPS):             # cached: only the flashing ones send anything
            t = self._track(s)
            if t is not None and not _flag(t, "mute") and _flag(t, "can_be_armed") and _flag(t, "arm"):
                now.add(s)
            self._send_led(s, P_MUTE, self._on_led_state(t))
        for s in flashing - now:                # stopped flashing: the DM1000 may miss the change,
            self._schedule_resync([(s, P_MUTE)])  # so send the steady state again shortly after
        self._on_flashing = now
        self._led_log = True

    def _send_all_leds(self):
        if self._unit is None:
            return
        self._send_mode_leds()
        self._send_flip_led()
        self._send_pin_led()
        for s in range(NUM_STRIPS):
            self._send_leds(s)

    def _on_transport_changed(self):
        # Changed in Live (clip launch, GUI, ...). The DM1000 ignores a transport LED change
        # it did not ask for, but takes it when sent again a moment later: send, then repeat.
        self._send_transport()
        if self._unit == 0:
            self._schedule_resync([(ZONE_TRANSPORT, T_STOP), (ZONE_TRANSPORT, T_PLAY),
                                   (ZONE_TRANSPORT, T_REC), (ZONE_TRANSPORT2, 3)])

    def _send_transport(self):
        if self._unit != 0:                 # global LEDs go out on the first port only
            return
        self._send_daw_leds()
        song = self.song()
        self._send_led(ZONE_TRANSPORT, T_PLAY, song.is_playing)
        self._send_led(ZONE_TRANSPORT, T_STOP, not song.is_playing)
        self._send_led(ZONE_TRANSPORT, T_REC, song.record_mode)
        self._send_led(ZONE_TRANSPORT2, 3, song.loop)

    def _send_daw_leds(self):
        if self._unit != 0:
            return
        song = self.song()
        state = {"overdub": "arrangement_overdub",
                 "punch_in": "punch_in", "punch_out": "punch_out",
                 "auto_arm": "session_automation_record", "session_rec": "session_record",
                 "back_to_arr": "back_to_arranger"}
        for key, fn in DAW_KEYS.items():
            if fn in state:
                self._send_led(key[0], key[1], _flag(song, state[fn]))
            elif fn == "arm_all":
                try:
                    armed = any(_flag(t, "arm") for t in song.tracks if _flag(t, "can_be_armed"))
                except Exception:
                    armed = False
                self._send_led(key[0], key[1], armed)
            elif fn in ("input_patch", "output_patch"):
                self._send_patch_led(key, fn)

    def _flash_metro_led(self):
        # Metronome key: while playing it flashes with the beat (metronome off: dark with a flash
        # on each beat; on: lit with a dark blink on each beat). Stopped: steady on / off.
        if not self._online:
            return
        song = self.song()
        try:
            metro = bool(song.metronome)
            if song.is_playing:
                beat = (song.current_song_time % 1.0) < TAP_FLASH_ON
                on = (not beat) if metro else beat
            else:
                on = metro
        except Exception:
            return
        self._led_log = False
        for key, fn in DAW_KEYS.items():
            if fn == "metronome":
                self._send_led(key[0], key[1], on)
        self._led_log = True

    def _flash_tap_led(self):
        # Beat flash on the tap-tempo key (only changes are sent: on and off once per beat).
        if not TAP_FLASH or not self._online:
            return
        song = self.song()
        try:
            on = song.is_playing and (song.current_song_time % 1.0) < TAP_FLASH_ON
        except Exception:
            on = False
        for key, fn in DAW_KEYS.items():
            if fn == "tap":
                self._send_led(key[0], key[1], on)

    def _send_patch_led(self, key, fn):
        # Patch keys: lit in the first menu, flashing in the second, off otherwise.
        active = _SHARED.mode == (MODE_INPUT if fn == "input_patch" else MODE_OUTPUT)
        if active and _SHARED.patch_menu == 1:
            active = (self._tick // ON_FLASH_TICKS) % 2 == 0
        self._led_log = False
        self._send_led(key[0], key[1], active)
        self._led_log = True

    def _meter_level(self, v):
        if v < 0.002:                       # silence / start-up noise
            return 0
        db = self._live_db(v)
        for thr, level in METER_STEPS:
            if db >= thr:
                return level
        return 0

    def _update_meters(self):
        if not METERS or time.time() < self._meter_hold_until:
            return
        self._meter_pos = (self._meter_pos + 1) % METER_HOLD_POLLS
        for st in range(NUM_STRIPS):
            if _SHARED.mode == MODE_STEP:       # step editor: the meters show the playhead
                level = self._step_meter_level(st)
                for side in ((0, 0x10) if METER_STEREO else (0,)):
                    if self._meter_cache.get((st, side)) != level:
                        self._meter_cache[(st, side)] = level
                        self._send_midi((0xA0, st, side + level))
                continue
            t = self._track(st)
            raw = {}
            for side, attr in ((0, "output_meter_left"), (0x10, "output_meter_right")):
                level = 0
                if t is not None:
                    try:
                        level = self._meter_level(float(getattr(t, attr)))
                    except Exception:
                        level = 0
                raw[side] = level
            sides = ((0, raw[0]), (0x10, raw[0x10])) if METER_STEREO else ((0, max(raw[0], raw[0x10])),)
            for side, level in sides:
                key = (st, side)
                hist = self._meter_hist.get(key)
                if hist is None:
                    hist = self._meter_hist[key] = [0] * METER_HOLD_POLLS
                hist[self._meter_pos] = level
                level = max(hist)           # peak hold: one message per real change
                if self._meter_cache.get(key) != level:
                    self._meter_cache[key] = level
                    self._send_midi((0xA0, st, side + level))

    def _clear_meters(self, unused_only=False):
        # Also run by the keep-alive instance: the desk shows a power-on dot pattern on any
        # meter the host never writes, so its port's meters must be zeroed too.
        for st in range(NUM_STRIPS):
            if unused_only and self._track(st) is not None:
                continue                    # live meter data keeps this strip up to date
            self._meter_hist.pop((st, 0), None)
            self._meter_hist.pop((st, 0x10), None)
            self._send_midi((0xA0, st, 0x00))
            self._meter_cache[(st, 0)] = 0
            if METER_STEREO:
                self._send_midi((0xA0, st, 0x10))
                self._meter_cache[(st, 0x10)] = 0

    def _scribble(self, t):
        try:
            name = t.name
        except Exception:
            name = ""
        return self._short(name, 4)    # e.g. "1 Analog" -> "1Anl", "Lead Vocal" -> "LdVc"

    def _send_display(self, cell, text):
        if self._name_cache.get(cell) == text:
            return
        self._name_cache[cell] = text
        self._send_midi((0xF0, 0x00, 0x00, 0x66, 0x05, 0x00, 0x10, cell) +
                        tuple(ord(c) for c in _ascii(text)) + (0xF7,))

    def _send_main(self, line1, line2):
        # The 2x40 information box (Insert Display page, F2): 8 cells of 10 characters, top row
        # cells 0-3, bottom row cells 4-7 (HUI SysEx zone 0x12). Only changed cells are sent.
        if self._unit != 0:
            return
        for row, text in ((0, line1), (1, line2)):
            text = _ascii(text)
            text = (text + " " * 40)[:40]
            for k in range(4):
                cell = row * 4 + k
                chunk = text[k * 10:(k + 1) * 10]
                key = ("main", cell)
                if self._name_cache.get(key) == chunk:
                    continue
                self._name_cache[key] = chunk
                self._send_midi((0xF0, 0x00, 0x00, 0x66, 0x05, 0x00, 0x12, cell) +
                                tuple(ord(c) for c in chunk) + (0xF7,))

    def _value_text(self, p):
        try:
            return p.str_for_value(p.value)
        except Exception:
            try:
                return str(p)
            except Exception:
                return ""

    def _update_lcd(self):
        try:
            self._update_lcd_inner()
        except Exception as e:
            self._dead_device(e)

    def _update_lcd_inner(self):
        # 2x40 display: 4 parameters (the group the 4 knobs below the display control):
        # names on the top line, values on the bottom line, 10 characters each.
        if not self._online:
            return
        if _SHARED.browse is not None:
            self._browse_tick()
        if _SHARED.browse is not None:
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            else:
                self._send_main(*self._browse_lines())
            return
        if _SHARED.new_clip is not None:
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            else:
                self._send_main(*self._new_clip_lines())
            return
        if _SHARED.menu:                        # the [F1] settings menu, in any mode
            self._send_lcd_knobs()
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            else:
                self._send_main(*self._menu_lines())
            return
        if _SHARED.mode == MODE_STEP:
            self._send_lcd_knobs()
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            else:
                self._send_main(*self._step_lines())
            return
        if _SHARED.mode in PATCH_MODES and _SHARED.joy_learn is None:
            self._send_main(*self._patch_lines())
            return
        if _SHARED.mode == MODE_CLIP and _SHARED.joy_learn is None:
            self._send_lcd_knobs()
            clip = self._detail_clip()
            self._send_led(ZONE_PARAM, PE_BYPASS, clip is not None and _flag(clip, "muted"))
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            elif self._launch_on():
                self._send_main(*self._launch_lines())
            else:
                top, bottom = self._clip_lines()
                self._send_main(top, self._with_pos(bottom) if self._detail_clip() is not None else bottom)
            return
        if _SHARED.mode == MODE_CUSTOM and _SHARED.joy_learn is None:
            self._send_lcd_knobs()
            if _SHARED.overlay and time.time() < _SHARED.overlay_until:
                self._send_main(*_SHARED.overlay)
            else:
                top, bottom = self._custom_lines()
                self._send_main(top, bottom if _SHARED.cust_assign else self._with_pos(bottom))
            return
        if _SHARED.joy_learn is not None:
            self._send_main("JOYSTICK: turn the knob for %s" %
                            ("X (L/R)" if not _SHARED.joy_learn else "Y (F/B)"),
                            "X: %s   (F1: cancel)" % (self._name(_SHARED.joy_learn[0])
                                                          if _SHARED.joy_learn else "-"))
        elif _SHARED.overlay and time.time() < _SHARED.overlay_until:
            self._send_main(*_SHARED.overlay)
        elif _SHARED.dev is None:
            self._send_main("No device selected", "Select a device in Live (blue hand)")
        else:
            top, bottom = "", ""
            params = _SHARED.dev_params
            for k in range(4):
                idx = _SHARED.lcd_group * 4 + k
                p = params[idx] if idx < len(params) else None
                top += self._short(p.name, 9) + " " if p is not None else " " * 10
                bottom += self._short(self._value_text(p), 9) + " " if p is not None else " " * 10
            self._send_lcd_knobs()
            self._send_main(top, self._with_pos(bottom))
        self._send_led(ZONE_PARAM, PE_BYPASS, _SHARED.dev is not None and not self._dev_on())

    def _counter_digits(self):
        # 8 display positions, left to right: digit | 0x10 when a dot follows it, 0x20 = blank
        # (blanks only on the left). Returns None if Live cannot give the time.
        song = self.song()
        try:
            if COUNTER == "smpte":
                fmt = getattr(Live.Song.TimeFormat, COUNTER_SMPTE)
                t = song.get_current_smpte_song_time(fmt)
                groups = [(t.hours, 2), (t.minutes, 2), (t.seconds, 2), (t.frames, 2)]
            else:
                t = song.get_current_beats_song_time()
                groups = [(t.bars, 4), (t.beats, 2), (t.sub_division, 2)]
        except Exception:
            return None
        out = []
        for gi, (value, width) in enumerate(groups):
            text = ("%d" % max(0, int(value)))[-width:]
            blank_ok = gi == 0                  # only the first group gets leading blanks
            text = text.rjust(width, " " if blank_ok else "0")
            for ci, ch in enumerate(text):
                code = 0x20 if ch == " " else int(ch)
                if ci == width - 1 and gi < len(groups) - 1 and code != 0x20:
                    code |= 0x10                # dot between groups
                out.append(code)
        return out[-8:]

    def _update_counter(self):
        if not COUNTER or not self._online:
            return
        beats = COUNTER != "smpte"
        self._send_led(ZONE_COUNTER_LEDS, 0, not beats)    # TIME CODE
        self._send_led(ZONE_COUNTER_LEDS, 1, False)        # FEET
        self._send_led(ZONE_COUNTER_LEDS, 2, beats)        # BEATS
        digits = self._counter_digits()
        last = getattr(self, "_counter_last", None)
        if digits is None or digits == last:
            return
        if last is None:
            left = 0
        else:
            left = min(i for i in range(8) if digits[i] != last[i])
        self._counter_last = digits
        # Sent right to left (rightmost digit first), from the rightmost position down to
        # the leftmost one that changed: usually just the last one or two digits.
        self._send_midi((0xF0, 0x00, 0x00, 0x66, 0x05, 0x00, 0x11) +
                        tuple(digits[i] for i in range(7, left - 1, -1)) + (0xF7,))

    def _send_names(self):
        try:
            self._send_names_inner()
        except Exception as e:
            self._dead_device(e)

    def _send_names_inner(self):
        if not NAMES or self._unit is None:
            return
        dev_names = _SHARED.mode == MODE_DEVICE and DEVICE_SCRIBBLES
        for st in range(NUM_STRIPS):
            if _SHARED.menu:
                self._send_display(st, self._menu_scribble(st))
                continue
            if _SHARED.mode == MODE_STEP:
                self._send_display(st, self._step_scribble(st))
                continue
            if _SHARED.mode in PATCH_MODES:
                t = self._track(st)
                kind = self._patch_kind()
                rt = self._routing(t, kind, _SHARED.patch_menu == 1)[1] if t is not None else None
                self._send_display(st, self._short(rt.display_name, 4) if rt is not None else "    ")
                continue
            if self._launch_on():               # the launcher: its columns are tracks
                t = self._track(st)
                self._send_display(st, self._scribble(t) if t is not None else "    ")
                continue
            if _SHARED.mode == MODE_CLIP:
                self._send_display(st, clip_params()[self._unit + st].short.ljust(4)[:4])
                continue
            if _SHARED.mode == MODE_CUSTOM:
                p = self._custom_param(st)
                if _SHARED.cust_assign and _SHARED.cust_target == self._unit + st:
                    params = self._menu_params()
                    if params:
                        p = params[max(0, min(len(params) - 1, _SHARED.cust_menu))]
                self._send_display(st, self._short(p.name, 4) if p is not None else "    ")
                continue
            if dev_names:
                p = self._dev_param(st)
                self._send_display(st, self._short(p.name, 4) if p is not None else "    ")
                continue
            t = self._track(st)
            self._send_display(st, self._scribble(t) if t is not None else "    ")
        if self._unit == 0:                 # cell 8 = SELECT ASSIGN readout
            if _SHARED.browse is not None:
                self._send_display(8, "Brws")
            elif _SHARED.menu:
                self._send_display(8, self._menu_short())
            elif _SHARED.mode == MODE_DEVICE:
                self._send_display(8, "Dv%2d" % (self._dev_page() + 1))
            elif _SHARED.mode == MODE_CLIP:
                self._send_display(8, "Lnch" if _SHARED.launcher else "Clip")
            elif _SHARED.mode == MODE_STEP:
                if _SHARED.lane_assign is not None:
                    self._send_display(8, "Asg%d" % (_SHARED.lane_assign + 1))
                elif self._lane_param(_SHARED.lane_sel) is not None:
                    self._send_display(8, "Env%d" % (_SHARED.lane_sel + 1))
                elif self._drum_on():
                    self._send_display(8, self._drum_short())     # the focus pad
                else:
                    self._send_display(8, "%-4s" % self._step_layer_short())
            elif _SHARED.mode in PATCH_MODES:
                self._send_display(8, ("In %d" if _SHARED.mode == MODE_INPUT else "Out%d") %
                                   (_SHARED.patch_menu + 1))
            elif _SHARED.mode == MODE_CUSTOM:
                self._send_display(8, ("Asg%d" if _SHARED.cust_assign else "Cst%d") % (_SHARED.cust_bank + 1))
            else:
                self._send_display(8, MODE_SHORT.get(_SHARED.mode, "    "))

    def _send_all(self, reset=False):
        # Push everything that differs from what the desk shows. reset=True (the desk has just
        # come online, so its state is unknown) forgets the caches and sends everything once.
        if self._unit is None:
            return
        if reset:
            self._counter_last = None           # repaint the whole counter
            self._led_state = {}
            self._knob_cache = [None] * NUM_STRIPS
            self._last_tx = [None] * NUM_STRIPS
            self._name_cache = {}
        for s in range(NUM_STRIPS):
            self._send_fader(s)
            self._send_knob(s)
        self._send_all_leds()
        self._send_transport()
        self._send_names()

    def _shutdown_desk(self):
        # Live is closing, or the script is switched off / restarted (also on loading a Set: the
        # new instance repaints everything straight away). Like Ableton's Mackie script: say
        # so on the display and clear what would otherwise stay frozen. Faders stay where they
        # are (dropping them would jerk the motors on every Set load).
        if self._unit is None:                      # joystick port: ROUTING LEDs off
            for w in ROUTE_N + (ROUTE_DIRECT,):
                self._send_midi((0xB0 + JOY_CHANNEL, 0x01, w))
            return
        for key, on in list(self._led_state.items()):
            if on:
                self._send_midi((0xB0, 0x0C, key[0]))
                self._send_midi((0xB0, 0x2C, key[1]))
        self._led_state = {}
        for cell in range(9):                       # strip names + SELECT ASSIGN
            self._send_midi((0xF0, 0x00, 0x00, 0x66, 0x05, 0x00, 0x10, cell) +
                            tuple(ord(c) for c in "    ") + (0xF7,))
        self._name_cache = {}
        if self._unit == 0:
            for row, text in ((0, "Ableton Live"), (1, "DM1000HUI offline")):
                line = text.center(40)
                for k in range(4):
                    self._send_midi((0xF0, 0x00, 0x00, 0x66, 0x05, 0x00, 0x12, row * 4 + k) +
                                    tuple(ord(c) for c in line[k * 10:(k + 1) * 10]) + (0xF7,))

    def _joy_message(self, line1, line2):
        _SHARED.overlay = (line1, line2)
        _SHARED.overlay_until = time.time() + 2.0

    def _with_pos(self, line):
        # Bottom-right corner: the position alternates with the end of the 4th value.
        tag = self._pos_tag()
        if not tag or (self._tick // POS_BLINK_TICKS) % 2:
            return line
        return line.ljust(40)[:40 - len(tag) - 1] + " " + tag

    def _pos_tag(self):
        # Which group of four the display shows, out of how many (device, custom and clip modes).
        if _SHARED.menu:
            return self._menu_pos_tag()
        if _SHARED.mode == MODE_STEP:
            return self._step_pos_tag()
        if _SHARED.mode == MODE_CUSTOM:
            return "%d/4" % ((_SHARED.cust_last or 0) // 4 + 1)
        if _SHARED.mode == MODE_CLIP:
            return "%d/4" % (_SHARED.clip_group + 1)
        n = len(_SHARED.dev_params)             # device, pan and send modes: the device's four shown
        return "%d/%d" % (_SHARED.lcd_group + 1, max(1, (n + 3) // 4)) if n else ""

    def _send_lcd_knobs(self):
        # Rings and ENTER boxes of the 4 knobs below the display (only changes are sent).
        for k, p in enumerate(self._lcd_params()):
            self._send_led(ZONE_PARAM, PE_SEL1 + k, self._is_on(p))   # ENTER box filled = switch on
            ring = self._ring_value(p)
            key = ("lcdring", k)
            if self._name_cache.get(key) != ring:
                self._name_cache[key] = ring
                self._send_midi((0xB0, LCD_RING_CC + k, ring))

    def _lcd_params(self):
        # The 4 parameters on the knobs below the display: in custom mode the custom V-pots of
        # the group of four holding the last V-pot turned (1-4, 5-8, 9-12, 13-16); otherwise
        # the device's current group of four.
        if _SHARED.menu:
            return self._menu_cells()
        if _SHARED.mode == MODE_STEP:
            return self._step_cells()
        if _SHARED.mode == MODE_CUSTOM:
            g0 = ((_SHARED.cust_last or 0) // 4) * 4
            out = []
            for g in range(g0, g0 + 4):
                q = _SHARED.custom[16 * _SHARED.cust_bank + g]
                try:
                    q.value
                except Exception:
                    q = None
                out.append(q)
            return out
        if _SHARED.mode == MODE_CLIP:
            g0 = _SHARED.clip_group * 4
            return clip_params()[g0:g0 + 4]
        params = _SHARED.dev_params
        return [params[i] if i < len(params) else None
                for i in range(_SHARED.lcd_group * 4, _SHARED.lcd_group * 4 + 4)]
