# Transport, the DAW functions on the User Defined Keys, scrub / shuttle and REW / FF repeat.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


DAW_SWITCHES = {"metronome": "metronome", "punch_in": "punch_in", "punch_out": "punch_out",
                "overdub": "arrangement_overdub", "auto_arm": "session_automation_record",
                "session_rec": "session_record"}
DAW_CALLS = {"re_enable": "re_enable_automation", "capture": "capture_midi", "redo": "redo",
             "capture_scene": "capture_and_insert_scene", "stop_clips": "stop_all_clips",
             "tap": "tap_tempo", "set_cue": "set_or_delete_cue", "next_cue": "jump_to_next_cue",
             "prev_cue": "jump_to_prev_cue"}


class TransportMixin(object):
    def _update_repeat(self):
        rep = _SHARED.repeat
        if not rep:
            return
        port, start, last = rep
        now = time.time()
        if now - start >= REPEAT_DELAY and now - last >= 0.1:
            _SHARED.repeat = (port, start, now)
            try:
                self.song().jump_by(-REPEAT_BEATS if port == T_REWIND else REPEAT_BEATS)
            except Exception:
                pass

    # ---- the DAW functions (DAW_KEYS in settings.py): a song switch to flip, a song call, or
    # a _daw_<name> method below ----
    def _daw_key(self, fn):
        song = self.song()
        self.log_message("DM1000HUI: DAW key -> %s" % fn)
        try:
            if fn in DAW_SWITCHES:
                name = DAW_SWITCHES[fn]
                setattr(song, name, not getattr(song, name))
            elif fn in DAW_CALLS:
                getattr(song, DAW_CALLS[fn])()
            else:
                handler = getattr(self, "_daw_" + fn, None)
                if handler is not None:
                    handler(song)
        except Exception as e:
            self.log_message("DM1000HUI: DAW key %s failed: %s" % (fn, e))
        self._send_daw_leds()

    def _daw_to_loop_start(self, song):
        song.current_song_time = song.loop_start

    def _daw_loop_in(self, song):
        end = song.loop_start + song.loop_length
        start = song.current_song_time
        if start < end:
            song.loop_start = start
            song.loop_length = end - start

    def _daw_loop_out(self, song):
        length = song.current_song_time - song.loop_start
        if length > 0:
            song.loop_length = length

    def _daw_monitor(self, song):
        t = song.view.selected_track
        if _flag(t, "can_be_armed"):
            t.current_monitoring_state = (t.current_monitoring_state + 1) % 3

    def _daw_arm_all(self, song):
        armable = [t for t in song.tracks if _flag(t, "can_be_armed")]
        new = not any(_flag(t, "arm") for t in armable)
        for t in armable:
            _set_flag(t, "arm", new)

    def _daw_scene_fire(self, song):
        song.view.selected_scene.fire()

    def _daw_back_to_arr(self, song):
        song.back_to_arranger = False

    def _daw_input_patch(self, song):
        self._daw_patch(MODE_INPUT)

    def _daw_output_patch(self, song):
        self._daw_patch(MODE_OUTPUT)

    def _daw_patch(self, mode):
        # Each press: first menu (type) -> second menu (channel) -> exit.
        if _SHARED.mode == mode and _SHARED.patch_menu == 0 and self._menu2_usable():
            _SHARED.patch_menu = 1
            for inst in list(_SHARED.instances):
                inst._on_mode_changed()
        elif _SHARED.mode == mode:
            back = _SHARED.prev_mode if _SHARED.prev_mode not in PATCH_MODES else MODE_PAN
            self._set_mode(back)
        else:
            if _SHARED.mode not in PATCH_MODES:
                _SHARED.prev_mode = _SHARED.mode
            _SHARED.patch_last = None
            _SHARED.patch_menu = 0
            self._set_mode(mode)

    def _daw_clip(self, song):
        self._toggle_clip_mode()

    def _daw_scene_step(self, song):
        if self._edit_mod():
            self._scene_edit(self._edit_mod())
            return
        scenes = list(song.scenes)
        cur = song.view.selected_scene
        i = scenes.index(cur) if cur in scenes else 0
        j = max(0, min(len(scenes) - 1, i + (-1 if _SHARED.option else 1)))
        song.view.selected_scene = scenes[j]
        name = scenes[j].name.strip()
        self._joy_message("Scene %d%s" % (j + 1, (": " + name) if name else ""),
                          "AUTO TOUCH launches it" if j != i else
                          ("first scene" if j == 0 else "last scene"))

    def _daw_unmute_all(self, song):
        for t in list(song.tracks) + list(song.return_tracks):
            _set_flag(t, "mute", False)

    def _daw_unsolo_all(self, song):
        for t in list(song.tracks) + list(song.return_tracks):
            _set_flag(t, "solo", False)

    def _daw_view(self, song):
        view = Live.Application.get_application().view
        view.show_view("Arranger" if view.is_view_visible("Session") else "Session")

    def _daw_browser(self, song):
        view = Live.Application.get_application().view
        if view.is_view_visible("Browser"):
            view.hide_view("Browser")
        else:
            view.show_view("Browser")

    def _jog(self, val):
        # SCRUB: move the playhead by `delta` 16ths. SHUTTLE: the wheel sets a speed and
        # direction, and the playhead keeps moving (see _update_shuttle) until it is turned
        # back to zero, STOP is pressed or the mode is left.
        delta = (val & 0x3F) * (1 if val & 0x40 else -1)
        if _SHARED.wheel == "shuttle":
            _SHARED.shuttle = max(-SHUTTLE_MAX, min(SHUTTLE_MAX, _SHARED.shuttle + delta))
            return
        self._move_playhead(delta * JOG_BEATS)

    def _move_playhead(self, beats):
        song = self.song()
        try:
            if song.is_playing:
                song.scrub_by(beats)
            else:
                song.current_song_time = max(0.0, song.current_song_time + beats)
        except Exception:
            pass

    def _update_shuttle(self):
        if _SHARED.wheel == "shuttle" and _SHARED.shuttle:
            self._move_playhead(_SHARED.shuttle * SHUTTLE_BEATS)

    def _set_wheel(self, mode):
        if _SHARED.wheel != mode:
            self.log_message("DM1000HUI: wheel mode -> %s" % (mode or "off (desk parameter wheel)"))
        _SHARED.wheel = mode
        _SHARED.shuttle = 0
        for inst in list(_SHARED.instances):
            inst._send_mode_leds()
