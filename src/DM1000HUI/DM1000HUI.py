# Ableton Live 12 remote script: Yamaha DM1000 in HUI mode.
# One instance per DM1000 remote MIDI port: DM1000HUI (offset 0, faders 1-8 and the master
# section), DM1000HUI_2 (offset 8, faders 9-16) and DM1000HUI_3 (offset None: the joystick and
# ROUTING port). The _2 / _3 folders only import this file. All instances share one sliding
# window of PAGE_SIZE tracks (shown as Live's red box), so all 16 faders move together.
# The class is assembled from the mixins in the other files of this folder:
#   persist.py tracks.py strips.py surface.py patch.py custom.py device.py edit.py browser.py clip.py transport.py joystick.py controls.py
# settings.py holds VERSION, DEBUG and every key / timing setting.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)
from _Framework.ControlSurface import ControlSurface
from .persist import StateMixin
from .tracks import TracksMixin
from .strips import StripsMixin
from .surface import SurfaceMixin
from .patch import PatchMixin
from .custom import CustomMixin
from .device import DeviceMixin
from .edit import EditMixin
from .browser import BrowserMixin
from .clip import ClipMixin
from .transport import TransportMixin
from .joystick import JoystickMixin
from .controls import InputMixin
from .stepedit import StepEditMixin
from .stepnotes import StepNotesMixin
from .stepview import StepViewMixin
from .steplock import StepLockMixin
from .menu import MenuMixin
from .pagetools import StepPageMixin
from .launcher import LauncherMixin
from .drum import DrumMixin
from .audio import AudioStepMixin
from .warp import AudioWarpMixin
from .liveapi import api_report


class DM1000HUI(StateMixin, TracksMixin, StripsMixin, SurfaceMixin,
                PatchMixin, CustomMixin, DeviceMixin, EditMixin,
                BrowserMixin, ClipMixin, TransportMixin, JoystickMixin,
                InputMixin, StepEditMixin, StepNotesMixin, StepViewMixin,
                StepLockMixin, StepPageMixin, MenuMixin, LauncherMixin, DrumMixin,
                AudioStepMixin, AudioWarpMixin, ControlSurface):
    def __init__(self, c_instance, offset=0):
        super(DM1000HUI, self).__init__(c_instance)
        self._unit = offset         # 0 / 8: which strips of the window this port drives; None = keep-alive only
        self._tag = "[joy]" if offset is None else "[u%d]" % offset    # port tag in log lines
        self._rx_clamp = [None] * NUM_STRIPS    # desk position to return to when it went past Live's range
        self._zone = 0
        self._msb = [0] * NUM_STRIPS
        self._touched = set()
        self._last_send = [0.0] * NUM_STRIPS
        self._ignore_until = [0.0] * NUM_STRIPS
        self._last_rx = [None] * NUM_STRIPS     # last 14-bit value accepted from the surface
        self._last_tx = [None] * NUM_STRIPS     # last 14-bit value we sent
        self._rx_time = [0.0] * NUM_STRIPS
        self._rx_pending = [False] * NUM_STRIPS  # surface moved a fader and has not been confirmed yet
        self._last_mirror = [0.0] * NUM_STRIPS
        self._led_state = {}                    # (zone, port) -> last sent on/off
        self._led_log = True                    # False during the silent refreshes
        self._key_resync = {}                   # (zone, port) -> ticks at which to resend that LED
        self._last_sel = None                   # selected track as of the last tick (poll fallback)
        self._knob_cache = [None] * NUM_STRIPS  # last ring value sent per V-pot
        self._clear_again_tick = None           # tick for the second meter clear after coming online
        self._meter_cache = {}                  # (strip, side) -> level last sent
        self._meter_hist = {}                   # (strip, side) -> last METER_HOLD_POLLS levels
        self._meter_pos = 0
        self._name_cache = {}
        self._meter_hold_until = 0.0
        self._tick = 0
        self._online = False
        self._missed = 0
        self._track_listeners = []
        first = not _SHARED.instances
        if first:
            _SHARED.pin = PIN_DEFAULT
        _SHARED.instances.append(self)
        if first:
            self._forget_set()                  # a new Set (or Live just started): drop old objects
            try:
                self._state_load()
            except Exception as e:
                self.log_message("DM1000HUI: loading saved data failed: %s" % e)
        with self.component_guard():
            song = self.song()
            _SHARED.song = song
            song.add_visible_tracks_listener(self._rebuild)
            song.add_return_tracks_listener(self._rebuild)
            song.add_is_playing_listener(self._on_transport_changed)
            song.add_record_mode_listener(self._on_transport_changed)
            song.add_loop_listener(self._on_transport_changed)
            song.view.add_selected_track_listener(self._on_selected)
            self._rebuild()
            self._devc = None
            if offset == 0:                 # one instance owns the blue hand
                try:
                    from _Framework.DeviceComponent import DeviceComponent
                    self._devc = DeviceComponent()
                    self.set_device_component(self._devc)
                    self._device_selection_follows_track_selection = False   # the script places the hand
                except Exception as e:
                    self.log_message("DM1000HUI: no device component (%s)" % e)
            if self._unit is not None:      # the joystick port does not speak HUI: no ping
                self._send_midi(PING)
        self.request_rebuild_midi_map()
        self.log_message("DM1000HUI loaded: version %s, unit offset %s, window %d tracks, file %s" %
                         (VERSION, offset, PAGE_SIZE, __file__))
        try:
            app = Live.Application.get_application()
            self.log_message("DM1000HUI: Live %d.%d.%d, %s" % (
                app.get_major_version(), app.get_minor_version(), app.get_bugfix_version(), api_report()))
        except Exception:
            pass

    def disconnect(self):
        song = self.song()
        for remove, fn in ((song.remove_visible_tracks_listener, self._rebuild),
                           (song.remove_return_tracks_listener, self._rebuild),
                           (song.remove_is_playing_listener, self._on_transport_changed),
                           (song.remove_record_mode_listener, self._on_transport_changed),
                           (song.remove_loop_listener, self._on_transport_changed),
                           (song.view.remove_selected_track_listener, self._on_selected)):
            try:
                remove(fn)
            except Exception:
                pass
        try:
            self._clear_meters()
            self._shutdown_desk()
        except Exception:
            pass
        self._clear_listeners()
        if self in _SHARED.instances:
            _SHARED.instances.remove(self)
        for h in [h for h in _SHARED.held if h[0] is self]:
            _SHARED.held.pop(h, None)
        super(DM1000HUI, self).disconnect()

    def build_midi_map(self, midi_map_handle):
        super(DM1000HUI, self).build_midi_map(midi_map_handle)
        script_handle = self._c_instance.handle()
        if self._unit is None:              # joystick port: its MCS PANNER channel
            for cc in range(128):
                Live.MidiMap.forward_midi_cc(script_handle, midi_map_handle, JOY_CHANNEL, cc)
            self.log_message("DM1000HUI: MIDI map built (joystick port)")
            return
        for cc in range(128):
            Live.MidiMap.forward_midi_cc(script_handle, midi_map_handle, 0, cc)
        for note in range(128):
            Live.MidiMap.forward_midi_note(script_handle, midi_map_handle, 0, note)
        self.log_message("DM1000HUI: MIDI map built")

    def update_display(self):
        super(DM1000HUI, self).update_display()
        self._tick += 1
        if self._unit is None:
            self._check_holds()
            if ROUTE_DEVICES and self._tick % 2 == 0:
                self._update_route_leds()   # the only thing this port sends: changed LEDs
            return
        if self._tick % PING_TICKS == 0:
            self._send_midi(PING)
            self._missed += 1
            if self._missed > OFFLINE_PINGS and self._online:
                self._online = False
                self.log_message("DM1000HUI: surface went offline")
        if self._unit == 0:
            self._check_holds()
            self._show_loaded_clip()
            try:
                self._state_tick()
            except Exception as e:
                self.log_message("DM1000HUI: saving data failed: %s" % e)
        now = time.time()
        for s in range(NUM_STRIPS):
            if self._rx_pending[s] and now - self._rx_time[s] > ECHO_BACK_DELAY:
                self._echo_fader(s, "settled")
        if self._unit == 0:
            self._update_repeat()
            self._poll_device()
            if _SHARED.mode in PATCH_MODES:     # flashing in the second menu: every tick
                for key, fn in DAW_KEYS.items():
                    if fn in ("input_patch", "output_patch"):
                        self._send_patch_led(key, fn)
            if self._tick % 3 == 0:
                self._send_daw_leds()           # metronome, overdub, punch... (changes only)
            self._flash_tap_led()
            self._flash_metro_led()
            self._send_custom_led()
            self._send_browse_led()
            self._update_shuttle()
            if self._tick % 2 == 0:
                self._update_lcd()
            self._update_counter()
        if _SHARED.mode == MODE_CLIP and self._unit == 0:
            self._check_clip_changed()
        if self._unit == 0:
            self._undo_tick()                   # close an undo step after a pause in editing
            if _SHARED.mode == MODE_STEP:
                self._step_check_clip()
                self._page_follow_tick()        # Page follow: show the page playing
                self._lane_poll_assign()        # an envelope lane waiting: a control clicked in Live
        if (_SHARED.menu and self._unit is not None and self._tick % 3 == 0 and
                _SHARED.mode not in (MODE_STEP, MODE_DEVICE, MODE_CUSTOM, MODE_CLIP)):
            for st in range(NUM_STRIPS):        # the menu's rings (tempo moved in Live ...)
                self._send_knob(st)
        if _SHARED.mode == MODE_STEP and self._unit is not None:   # step editor: poll the clip
            for st in range(NUM_STRIPS):        # (only changed values are sent)
                self._send_knob(st)
                self._send_fader(st)
                self._send_leds(st)
            self._send_names()
        elif _SHARED.mode in (MODE_DEVICE, MODE_CUSTOM, MODE_CLIP):   # no listeners for these: poll
            launcher = self._launch_on()
            for st in range(NUM_STRIPS):        # (only changed values are sent)
                self._send_knob(st)
                if launcher:
                    self._launch_leds(st)       # the clip launcher's grid
                if _SHARED.flip:
                    self._send_fader(st)
        elif _SHARED.mode in PATCH_MODES and self._tick % 3 == 0:
            for st in range(NUM_STRIPS):        # routing changed with the mouse (cached)
                self._send_knob(st)
            self._send_names()
        if self._unit is not None:
            sel = self.song().view.selected_track
            if sel != self._last_sel:
                self._last_sel = sel
                self._on_selected()
        if self._key_resync:
            due = []
            for key, ticks in list(self._key_resync.items()):
                left = [d for d in ticks if d > self._tick]
                if len(left) < len(ticks):
                    due.append(key)
                if left:
                    self._key_resync[key] = left
                else:
                    del self._key_resync[key]
            if due:
                self._resync_leds(due)
        if self._online and self._tick in getattr(self, "_resend_ticks", ()):
            self.log_message("DM1000HUI: startup resend of faders, names and LEDs")
            self._led_log = False
            self._send_all(reset=True)
            self._clear_meters()
            self._led_log = True
        if self._online and self._tick == self._clear_again_tick:
            self._clear_again_tick = None
            self._clear_meters(unused_only=True)  # the desk may redraw its pattern while it boots
        if self._online and self._unit is not None:
            self._flash_on_leds()
            self._update_meters()

    def _check_holds(self):
        # Long presses act as soon as the hold time is reached, while the key is still down; the
        # release that follows does nothing. A release before that time is the short press.
        now = time.time()
        if self._unit is None:
            for k, t0 in list(getattr(self, "_slot_down", {}).items()):
                if now - t0 >= SLOT_HOLD:
                    del self._slot_down[k]
                    self._route_press(k, True)
                    self._route_dirty(k)
            return
        if _SHARED.custom_down and now - _SHARED.custom_down >= CUSTOM_HOLD:
            _SHARED.custom_down = 0.0
            self._custom_key(True)
        if _SHARED.play_down and now - _SHARED.play_down >= PLAY_HOLD:
            _SHARED.play_down = 0.0
            try:
                song = self.song()
                song.stop_playing()
                song.current_song_time = 0.0
            except Exception:
                pass
        if _SHARED.effect_down and now - _SHARED.effect_down >= EFFECT_HOLD:
            _SHARED.effect_down = 0.0
            if _SHARED.browse is None:
                self._browse_start("swap", "effect")

    def _send_midi(self, midi_bytes, *args, **kw):   # (any optimized= from callers is ignored)
        # optimized=False: inside a Live update (listeners, our own key handling) Live otherwise
        # keeps only the LAST message per (status, CC) and drops the rest. HUI LEDs are a
        # zone-select + port pair on the same two CCs, so a burst of LED changes (e.g. OPTION +
        # [SOLO] on all tracks, or a preset load) would light only one of them.
        return super(DM1000HUI, self)._send_midi(midi_bytes, False)

    def lock_to_device(self, device):
        _SHARED.live_lock = device
        self.log_message("DM1000HUI: locked in Live to %s" % self._name(device))
        super(DM1000HUI, self).lock_to_device(device)

    def unlock_from_device(self, device):
        _SHARED.live_lock = None
        self.log_message("DM1000HUI: unlocked in Live")
        super(DM1000HUI, self).unlock_from_device(device)
