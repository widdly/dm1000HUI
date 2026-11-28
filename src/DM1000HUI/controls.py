# Everything received from the desk: receive_midi() and the button dispatch.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


def _clicks(val):
    # A V-pot / knob message as menu clicks: the DM1000 sends 8 per click (more when turned
    # fast), bit 6 set = clockwise.
    return max(1, (val & 0x3F) // 8) * (1 if val & 0x40 else -1)


class InputMixin(object):
    def receive_midi(self, midi_bytes):
        if DEBUG:
            self.log_message("%s RX " % self._tag + " ".join("%02X" % b for b in midi_bytes))
        if len(midi_bytes) < 3:
            return
        if self._unit is None:
            self._rx_joy_port(midi_bytes)
            return
        status = midi_bytes[0] & 0xF0
        if status == 0x90 and midi_bytes[1] == 0x00:
            self._rx_ping(midi_bytes[2])
            return
        if status != 0xB0:
            return
        cc, val = midi_bytes[1], midi_bytes[2]
        if cc == 0x0F:                       # zone select
            self._zone = val
        elif cc == 0x2F:                     # port on/off
            self._switch(self._zone, val & 0x0F, bool(val & 0x40))
        elif cc == 0x0D:                     # jog wheel
            self._jog(val)
        elif 0x00 <= cc < NUM_STRIPS:        # fader MSB
            self._msb[cc] = val
        elif 0x20 <= cc < 0x20 + NUM_STRIPS: # fader LSB -> apply
            self._rx_fader(cc - 0x20, val)
        elif 0x40 <= cc < 0x40 + NUM_STRIPS: # V-pot turn (bit 6 set = clockwise)
            self._rx_vpot(cc - 0x40, val)
        elif LCD_KNOB_CC <= cc < LCD_KNOB_CC + 4 and self._unit == 0:   # knobs below the display
            self._rx_lcd_knob(cc - LCD_KNOB_CC, val)
        elif cc == SCROLL_CC and self._unit == 0:                          # Tab Scroll left / right
            self._rx_tab(val)

    # ---- one method per kind of control. Where several owners compete (browsing, INSERT's
    # clip menu, the [F1] menu, the step editor ...) the first in each list takes the input ----
    def _rx_joy_port(self, midi_bytes):
        # The joystick / ROUTING port (DM1000HUI_3).
        if midi_bytes[0] == 0xB0 + JOY_CHANNEL:
            cc, v = midi_bytes[1], midi_bytes[2]
            now = time.time()
            if cc in (0x00, 0x01) and v in ROUTE_N + (ROUTE_DIRECT,) and _SHARED.mode == MODE_STEP:
                if v in ROUTE_N:            # step editor: the lock lanes
                    self._lane_button(ROUTE_N.index(v), cc == 0x00)
                elif cc == 0x00:            # DIRECT: list the lanes
                    for inst in list(_SHARED.instances):
                        if inst._unit == 0:
                            inst._lane_direct()
                self._route_dirty(ROUTE_N.index(v) if v in ROUTE_N else 8)
            elif cc in (0x00, 0x01) and v in ROUTE_N and ROUTE_DEVICES:
                k = ROUTE_N.index(v)
                if cc == 0x00:
                    self._slot_down = getattr(self, "_slot_down", {})
                    self._slot_down[k] = now
                else:
                    t0 = getattr(self, "_slot_down", {}).pop(k, None)
                    if t0 is not None:          # (a long hold has usually acted already)
                        self._route_press(k, now - t0 >= SLOT_HOLD)
                self._route_dirty(k)
            elif cc in (0x00, 0x01) and v == ROUTE_DIRECT:
                if cc == 0x00:
                    self._free_hand()
                self._route_dirty(8)
            elif cc in (0x02, 0x03):
                pass                            # joystick X / Y
            elif not (cc in (0x00, 0x01) and v in ROUTE_N + (0x09,)):
                # Anything else (STEREO, DIRECT, ...): log it to map it. 09 comes with joystick moves.
                self.log_message("DM1000HUI: joystick port message BE %02X %02X (unassigned)" % (cc, v))
            self._joystick(cc, v)
        else:
            self.log_message("DM1000HUI: joystick port message %s (unassigned)" %
                             " ".join("%02X" % b for b in midi_bytes))

    def _rx_ping(self, v):
        if v == 0x7F:                        # surface answered our ping
            self._missed = 0
            if not self._online:
                self._online = True
                self.log_message("DM1000HUI: surface online")
                self._meter_hold_until = time.time() + METER_HOLD
                self._clear_meters()
                self._clear_again_tick = self._tick + CLEAR_AGAIN_TICKS
                self._resend_ticks = [self._tick + d for d in STARTUP_RESEND]
                self._send_all(reset=True)   # its state is unknown: send everything
        elif v == 0x00:                      # surface pinging us: answer it
            self._send_midi((0x90, 0x00, 0x7F))

    def _rx_fader(self, s, val):
        if not self._online:
            return                      # left-over positions from before it came online
        t = self._track(s)
        p = self._fader_param(t, s)
        if p is not None and self._accept_fader(s):
            raw = (self._msb[s] << 7) | val
            now = time.time()
            self._last_rx[s] = raw
            self._rx_time[s] = now
            new = self._from_raw(p, raw)
            if self._stepped(p):
                # switch / list (flipped): nearest step, so past halfway turns a switch on;
                # on release the fader settles on the step's position (_rx_clamp below)
                new = max(p.min, min(p.max, float(int(round(new)))))
            back = self._to_raw(p, new)     # where Live's value sits on the desk scale
            self._rx_clamp[s] = back if abs(back - raw) > SAME_TOL else None
            if abs(new - p.value) > 1e-6:
                p.value = new
                if _SHARED.flip and _SHARED.mode == MODE_DEVICE:
                    self._show_group_of(s)          # Insert view jumps to this fader's group
                elif _SHARED.flip and _SHARED.mode == MODE_CLIP:
                    self._show_clip_group(self._unit + s)
                elif _SHARED.flip and _SHARED.mode == MODE_CUSTOM:
                    _SHARED.cust_last = self._unit + s
            if self._last_tx[s] != raw:
                if now - self._last_mirror[s] >= MIRROR_INTERVAL:
                    self._echo_fader(s, "mirror")
                else:
                    self._rx_pending[s] = True
            if self._rx_clamp[s] is not None:
                self._rx_pending[s] = True  # once it settles, return it to Live's limit

    def _rx_vpot(self, s, val):
        if (self, s) in _SHARED.held and _SHARED.browse is None:
            self._fold_turn(s, bool(val & 0x40))   # [SEL] held + its V-pot: fold a group
        elif _SHARED.browse is not None:            # browsing: scroll the list
            self._browse_turn(_clicks(val))
        elif _SHARED.new_clip is not None:          # INSERT's clip-length menu
            self._new_clip_turn(_clicks(val))
        elif _SHARED.menu:                          # the [F1] settings menu
            self._menu_vpot(self._unit + s, _clicks(val))
        elif _SHARED.mode == MODE_STEP:              # step editor: pitch / chord / settings
            self._step_turn(self._unit + s, _clicks(val))
        elif self._on_turn(s, 1 if val & 0x40 else -1):
            pass                                   # [ON] held: monitoring
        elif _SHARED.cust_assign:                    # assign mode: pick the V-pot / move the menu
            # the DM1000 sends 8 per click (more when turned fast): one menu item per click
            self._custom_menu_turn(self._unit + s, _clicks(val))
        elif _SHARED.mode in PATCH_MODES:
            self._patch_turn(self._track(s), 1 if val & 0x40 else -1)
        elif (_SHARED.joy_learn is not None and _SHARED.flip and
              _SHARED.mode in (MODE_DEVICE, MODE_CUSTOM)):
            # assigning the joystick while flipped: pick this strip's parameter (as when not
            # flipped), do not change the track volume the V-pot normally has in flip
            self._joy_learn_param(self._mode_param(self._track(s), s))
        else:
            self._turn_knob(self._track(s), (val & 0x3F) * (1 if val & 0x40 else -1), s)

    def _rx_lcd_knob(self, k, val):
        if _SHARED.browse is not None:
            self._browse_turn(_clicks(val))
        elif _SHARED.new_clip is not None:
            self._new_clip_turn(_clicks(val))
        elif _SHARED.menu:
            self._menu_knob(k, _clicks(val))
        elif _SHARED.mode == MODE_STEP:
            self._step_knob(k, _clicks(val))
        else:
            p = self._lcd_params()[k]
            if p is not None and _SHARED.mode == MODE_CUSTOM:
                _SHARED.cust_last = ((_SHARED.cust_last or 0) // 4) * 4 + k   # 2x40 shows it
            self._turn_dev(p, (val & 0x3F) * (1 if val & 0x40 else -1) / LCD_KNOB_DIV)

    def _rx_tab(self, val):
        d = 1 if val & 0x40 else -1
        if _SHARED.browse is not None:
            if val & 0x40:
                self._browse_open()             # Tab right: open / load
            else:
                self._browse_back()             # Tab left: up a level
        elif _SHARED.menu:
            self._menu_move(d)                  # menu: its groups
        elif _SHARED.mode == MODE_STEP:
            if _SHARED.option and self._drum_on():
                self._drum_move(d)              # drum view, OPTION: the pad window
            else:
                self._step_page_move(d)         # step editor: page
        elif self._launch_on():
            self._launch_scroll(d)              # launcher: scenes
        elif _SHARED.mode == MODE_CLIP:
            self._show_clip_group(4 * max(0, min(3, _SHARED.clip_group + d)))
        elif _SHARED.mode == MODE_CUSTOM:
            self._custom_bank(d)                # custom mode: bank
        else:
            self._move_lcd_group(d)

    # ---- button dispatch -------------------------------------------------------------
    # Every desk key (HUI zone, port) maps to one handler method in KEY_TABLE / ZONE_TABLE
    # below; the channel-strip zones 0-7 go to _strip_key. Handlers are called on press AND
    # release as handler(zone, port, down). To move a function to another key, change the key
    # constant in settings.py: _key_tables() refuses a key that is given two jobs.
    def _key_tables(self):
        tables = getattr(InputMixin, "_tables", None)
        if tables is None:
            keys, zones = {}, {}

            def add(key, handler):
                if key in keys:
                    raise ValueError("DM1000HUI: key %r is assigned twice (%s and %s)" %
                                     (key, keys[key], handler))
                keys[key] = handler
            for port in (WHEEL_SCRUB, WHEEL_SHUTTLE):
                add((ZONE_WHEEL, port), "_key_wheel")
            for port in (T_REWIND, T_FFWD):
                add((ZONE_TRANSPORT, port), "_key_rew_ff")
            for port in (0, 1, 3):                          # RETURN TO ZERO, TO END, LOOP
                add((ZONE_TRANSPORT2, port), "_key_locate")
            add(INC_KEY, "_key_inc_dec")
            add(DEC_KEY, "_key_inc_dec")
            add(ALT_KEY, "_key_alt")
            for key in OPTION_KEYS:
                add(key, "_key_option")
            add(DELETE_KEY, "_key_delete_dup")
            add(DUP_KEY, "_key_delete_dup")
            for key in DAW_KEYS:
                add(key, "_key_daw")
            add((ZONE_EDIT, 3), "_key_undo")
            add(CLIP_KEY, "_key_clip")
            add(FLIP_KEY, "_key_flip")
            for key in PIN_KEYS:
                add(key, "_key_pin")
            add(CUSTOM_KEY, "_key_custom")
            add(JOY_ASSIGN_KEY, "_key_joy_assign")
            add(DEV_NEXT_KEY, "_key_effect")
            zones[ZONE_TRANSPORT] = "_key_transport"        # PLAY / STOP / REC (REW / FF above)
            zones[ZONE_PARAM] = "_key_param"                # the Insert page of the display
            zones[ZONE_ASSIGN] = "_key_encoder_mode"        # [PAN], [AUX1]-[AUX5]
            zones[ZONE_NAV] = "_key_nav"                    # bank / channel
            tables = InputMixin._tables = (keys, zones)
        return tables

    def _switch(self, zone, port, down):
        if zone == ZONE_TRANSPORT and down and port in (T_STOP, T_PLAY, T_FFWD, T_REWIND) and _SHARED.wheel:
            self._set_wheel(None)               # the desk leaves scrub / shuttle on these keys too
        if zone == ZONE_TRANSPORT:              # the desk may light / clear these keys itself
            self._schedule_resync([(ZONE_TRANSPORT, T_STOP), (ZONE_TRANSPORT, T_PLAY),
                                   (ZONE_TRANSPORT, T_REC)], glob=True)
        elif zone == ZONE_TRANSPORT2 and port == 3:
            self._schedule_resync([(ZONE_TRANSPORT2, 3)], glob=True)
        if zone < NUM_STRIPS:
            self._strip_key(zone, port, down)
            return
        keys, zones = self._key_tables()
        name = keys.get((zone, port)) or zones.get(zone)
        if _SHARED.mode == MODE_STEP and not self._step_allows(name, zone, port):
            return                              # the step editor is a closed mode: [AUX6] leaves
        if name is not None:
            getattr(self, name)(zone, port, down)
        elif down:
            self.log_message("DM1000HUI unhandled zone=%02X port=%d" % (zone, port))   # to map it later

    def _step_allows(self, name, zone, port):
        # Keys that still work in the step editor: transport, the global DAW functions and the
        # modifiers. Mode keys, ROUTING, flip, browse and the track window are ignored.
        if name == "_key_daw":
            return DAW_KEYS[(zone, port)] not in ("input_patch", "output_patch")
        if name == "_key_nav":
            return port in (0, 2)               # CHANNEL -/+: previous / next MIDI track
        if name == "_key_param":
            if _SHARED.menu and PE_SEL1 <= port < PE_SEL1 + 4:
                return True                     # the menu's SELECT keys (page tools)
            return port == PE_INSERT and self._step_clip() is None     # INSERT on an empty slot
        return name in STEP_KEYS_ALLOWED

    # ---- channel strips: fader touch, V-pot push, [SEL] [ON] [SOLO] / rec ----
    def _strip_key(self, zone, port, down):
        if port == P_TOUCH:
            self._fader_touch(zone, down)
        elif port == P_VSEL:
            if down:
                self._vpot_push(zone)
        elif port in (P_SELECT, P_MUTE, P_SOLO, P_REC):
            self._schedule_resync([(zone, port)])
            self._strip_button(zone, port, down)

    def _fader_touch(self, zone, down):
        # The DM1000 derives 'touch' from fader motion (down on first movement, up ~0.5 s after
        # it stops), for motor moves too. Never rely on it except as a last confirmation point.
        if self._quiet(zone):                   # motor echo from a move we made
            return
        if down and _SHARED.flip and _SHARED.mode == MODE_CLIP and zone not in self._touched:
            p = clip_params()[self._unit + zone]
            if p.key in CLIP_BUTTONS:
                self._clip_push(p)              # press-only entry: touching the fader presses it
        if down:
            self._touched.add(zone)
        else:
            self._touched.discard(zone)
            if DEBUG and self._last_rx[zone] is not None:   # (fader scale measuring)
                self.log_message("%s MARK strip %d raw %d (touch released)" %
                                 (self._tag, zone, self._last_rx[zone]))
            if time.time() - self._rx_time[zone] < 1.0:
                self._echo_fader(zone, "release", force=True)

    def _vpot_push(self, zone):
        if _SHARED.browse is not None:          # browsing: push opens / loads
            self._browse_open()
            return
        if _SHARED.new_clip is not None:        # INSERT's clip-length menu: create the clip
            self._new_clip_create()
            return
        if _SHARED.menu:                        # the [F1] menu: push closes it
            self._menu_close()
            return
        if _SHARED.mode == MODE_STEP:           # step editor: show the step
            self._step_push(self._unit + zone)
            return
        if _SHARED.cust_assign:                 # assign mode: push assigns the menu item
            self._custom_menu_push(self._unit + zone)
            return
        if _SHARED.option:                      # OPTION/ALL + push: default
            if _SHARED.mode in PATCH_MODES:
                return                          # the V-pots choose routings: nothing to reset
            if _SHARED.mode in (MODE_DEVICE, MODE_CUSTOM, MODE_CLIP) and not _SHARED.flip:
                self._reset_knob(None, zone)
                if _SHARED.mode == MODE_DEVICE:
                    self._show_group_of(zone)
            elif self._track(zone) is not None:
                self._reset_knob(self._track(zone), zone)
            return
        if self._edit_mod():                    # Delete / Duplicate held
            self._vpot_edit(zone, self._edit_mod())
            return
        if _SHARED.mode in PATCH_MODES:         # patch mode: push = the patch key again (no arming):
            t = self._track(zone)               # menu 1 -> menu 2 -> back to the previous mode
            if t is not None:
                _SHARED.patch_last = t          # menu 2 is judged on this track
            self._daw_key("input_patch" if _SHARED.mode == MODE_INPUT else "output_patch")
            return
        if _SHARED.mode == MODE_CLIP:           # clip mode: switch / action / default, no arming
            self._clip_push(clip_params()[self._unit + zone])
            self._show_clip_group(self._unit + zone)
            return
        t = self._track(zone)                   # V-pot push: record-arm the track (every mode)
        if t is not None and _flag(t, "can_be_armed"):
            self._arm_press(t)

    def _strip_button(self, zone, port, down):
        # [SEL] [ON] [SOLO] and the HUI rec key of a strip.
        if _SHARED.mode == MODE_STEP:
            self._step_button(self._unit + zone, port, down)
            return
        if self._launch_on() and port in (P_SELECT, P_SOLO, P_MUTE):
            if down:
                self._launch_press(zone, port)  # clip launcher: a slot of the grid
            return
        if port == P_SELECT and not down:
            _SHARED.held.pop((self, zone), None)
        if port == P_SELECT and _SHARED.cust_assign:
            if down:                            # custom assign mode: [SEL] clears the V-pot
                g = self._unit + zone
                if _SHARED.custom[16 * _SHARED.cust_bank + g] is not None:
                    _SHARED.custom[16 * _SHARED.cust_bank + g] = None
                    self._joy_message("V-pot %d cleared" % (g + 1), "")
                    self._custom_refresh()
            return
        t = self._track(zone)
        if (port == P_SELECT and down and t is None and _SHARED.option and
                _SHARED.flip and self._fader_is_device()):
            self._reset_fader(None, zone)       # flipped device / custom fader with no track behind it
            return
        skip = self.__dict__.setdefault("_on_skip", set())
        if port == P_MUTE and not down and zone in skip:
            skip.discard(zone)                  # release after a SEL+ON stop: nothing more
            return
        if port == P_MUTE and down and t is not None and self._sel_held():
            try:
                t.stop_all_clips()              # [SEL] held + [ON]: stop this track's clips
                self._joy_message("%s: clips stopped" % t.name, "")
            except Exception:
                pass
            skip.add(zone)
            return
        if port == P_MUTE and self._on_press(zone, t, down):
            return                              # [ON] on a track with monitoring: timed (see _on_press)
        if t is None or not down:
            return
        if port == P_SELECT and _SHARED.option:
            self._reset_fader(t, zone)          # OPTION/ALL held + SEL: reset the fader
            return
        if port == P_SELECT:
            self._press_select(zone, t)
        elif port == P_MUTE:
            self._toggle_mute(t)
        elif port == P_SOLO:
            self._solo_press(t)
        elif port == P_REC and _flag(t, "can_be_armed"):
            self._arm_press(t)

    # ---- the other keys (see _key_tables) ----
    def _key_wheel(self, zone, port, down):     # DAW SCRUB / SHUTTLE: Parameter wheel mode
        self._schedule_resync([(ZONE_WHEEL, WHEEL_SCRUB), (ZONE_WHEEL, WHEEL_SHUTTLE)], glob=True)
        if down and not self._dedupe(zone, port):
            mode = "scrub" if port == WHEEL_SCRUB else "shuttle"
            self._set_wheel(None if _SHARED.wheel == mode else mode)

    def _key_rew_ff(self, zone, port, down):    # REWIND / FFWD: jump, repeating while held
        if down:
            self.song().jump_by(-4 if port == T_REWIND else 4)
            _SHARED.repeat = (port, time.time(), time.time())
        else:
            _SHARED.repeat = None

    def _key_transport(self, zone, port, down):     # PLAY / STOP / REC (other ports: nothing)
        song = self.song()
        if port == T_PLAY and not down:
            _SHARED.play_down = 0.0             # released before the hold time: nothing more
        elif not down:
            return
        elif port == T_PLAY:
            _SHARED.play_down = time.time()     # held for PLAY_HOLD: stop + start (_check_holds)
            if song.is_playing:
                song.stop_playing()             # PLAY while playing: stop
            else:
                try:
                    song.continue_playing()     # from the current position, not the start marker
                except Exception:
                    song.start_playing()
        elif port == T_STOP:
            song.stop_playing()
        elif port == T_REC:
            song.record_mode = not song.record_mode

    def _key_locate(self, zone, port, down):    # RETURN TO ZERO / TO END / LOOP
        if not down or self._dedupe(zone, port):
            return
        song = self.song()
        if port == 0:
            song.current_song_time = 0.0
        elif port == 1:
            song.current_song_time = song.last_event_time
        elif port == 3:
            song.loop = not song.loop

    def _key_inc_dec(self, zone, port, down):
        self._schedule_resync([INC_KEY, DEC_KEY], glob=True)
        if not down or self._dedupe(zone, port):
            return
        step = 1 if (zone, port) == INC_KEY else -1
        if _SHARED.menu and not (_SHARED.mode == MODE_STEP and _SHARED.option):
            self._menu_move(step)               # the [F1] menu: its groups, like Tab Scroll
            return
        if _SHARED.mode == MODE_STEP:
            if _SHARED.option:
                self._clip_step(step, True)     # step editor, OPTION: next / previous clip
            else:
                self._step_layer_key(step)      # step editor: next / previous layer
            return
        if _SHARED.mode == MODE_CLIP:
            self._clip_step(step, _SHARED.alt)  # clip slots (ALT/FINE: next clip, skipping empty)
        elif (_SHARED.active_slot is None and self._live_lock() is not None and
              self._locked_block("inc" if step > 0 else "dec")):
            pass                                # Live's lock holds the blue hand
        elif _SHARED.option:
            self._chain_step(step)              # OPTION/ALL: rack chains
        elif _SHARED.alt:
            self._end_device(step > 0)          # ALT/FINE: last / first device
        else:
            self._step_device(step, land_last=False)

    def _key_alt(self, zone, port, down):       # ALT/FINE held
        _SHARED.alt = bool(down)

    def _key_option(self, zone, port, down):    # OPTION held ([PAIR/GROUP] or DAW OPTION/ALL)
        _SHARED.option = bool(down)

    def _key_delete_dup(self, zone, port, down):    # Delete / Duplicate held
        self._schedule_resync([(zone, port)], glob=True)
        if (zone, port) == DELETE_KEY:
            _SHARED.del_held = bool(down)
        else:
            _SHARED.dup_held = bool(down)

    def _key_daw(self, zone, port, down):       # the DAW functions in DAW_KEYS
        self._schedule_resync([(zone, port)], glob=True)
        if down and not self._dedupe(zone, port):
            self._daw_key(DAW_KEYS[(zone, port)])

    def _key_undo(self, zone, port, down):
        if down and not self._dedupe(zone, port):
            self.song().undo()

    def _key_clip(self, zone, port, down):      # [AUX6]: clip mode on / off
        self._schedule_resync([CLIP_KEY], glob=True)
        if down and not self._dedupe(zone, port):
            if _SHARED.option and _SHARED.mode != MODE_STEP:
                self._launch_toggle()           # OPTION + [AUX6]: the clip launcher
            else:
                self._toggle_clip_mode()

    def _key_flip(self, zone, port, down):      # FADER MODE [FADER/AUX]
        if down:
            self._toggle_flip()
        self._schedule_resync([FLIP_KEY], glob=True)

    def _key_pin(self, zone, port, down):       # returns + master on the right-hand faders
        if down:
            self._toggle_pin()
        self._schedule_resync([PIN_LED], glob=True)

    def _key_custom(self, zone, port, down):
        # Short press: custom mode (acts at once); held for CUSTOM_HOLD: assign mode
        # (normally done by _check_holds while it is still held).
        self._schedule_resync([CUSTOM_KEY], glob=True)
        if down:
            if not self._dedupe(zone, port):
                _SHARED.custom_down = time.time()
                self._custom_key(False)
        elif _SHARED.custom_down:
            held = time.time() - _SHARED.custom_down
            _SHARED.custom_down = 0.0
            if held >= CUSTOM_HOLD:
                self._custom_key(True)

    def _key_joy_assign(self, zone, port, down):    # [F1] / [METER]
        if down and not self._dedupe(zone, port):
            self._menu_key()                    # the settings menu (OPTION: joystick assign)

    def _key_effect(self, zone, port, down):
        # DISPLAY ACCESS [EFFECT]: short = into / out of a rack chain, held = hot-swap browse,
        # while browsing = done, with Delete held = delete the device.
        if down and self._edit_mod():
            if not self._dedupe(zone, port):
                self._device_edit(self._edit_mod())
        elif down:
            if not self._dedupe(zone, port):
                _SHARED.effect_down = time.time()
        elif _SHARED.effect_down:
            held = time.time() - _SHARED.effect_down
            _SHARED.effect_down = 0.0
            if _SHARED.browse is not None:
                self._browse_stop()
            elif held >= EFFECT_HOLD:
                self._browse_start("swap", "effect")
            else:
                self._rack_step()

    def _key_param(self, zone, port, down):     # Insert page: INSERT / ASSIGN / SELECT 1-4 ...
        self._schedule_resync([(ZONE_PARAM, port)], glob=True)
        if down and not self._dedupe(zone, port):
            self._param_edit_key(port)

    def _key_encoder_mode(self, zone, port, down):  # ENCODER MODE [PAN], AUX SELECT [AUX1]-[AUX5]
        # The DM1000 may light its own key when pressed; put the host state back afterwards.
        self._schedule_resync([(ZONE_ASSIGN, p) for p in range(8)], glob=True)
        if down and port in ASSIGN_MODES:
            self._set_mode(ASSIGN_MODES[port])
        elif down:
            self.log_message("DM1000HUI unhandled assign key port %d" % port)

    def _key_nav(self, zone, port, down):       # channel / bank left / right
        if not down:
            return
        if _SHARED.mode == MODE_STEP:
            self._step_track(-1 if port == 0 else 1)
            return
        step = {0: -1, 1: -BANK_STEP, 2: 1, 3: BANK_STEP}.get(port)
        if step is not None:
            self._set_base(_SHARED.base + step)

    def _dedupe(self, zone, port):
        # Some keys reach both ports; act only once.
        now = time.time()
        last = _SHARED.last_key
        if last and last[0] == (zone, port) and now - last[1] < 0.15 and last[2] is not self:
            return True
        _SHARED.last_key = ((zone, port), now, self)
        return False
