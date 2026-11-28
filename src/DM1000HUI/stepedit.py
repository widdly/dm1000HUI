# Step editor: the MIDI clip in Live's Clip View as a 16-step sequencer (MIDIbox SEQ style).
# Strip n = step n of the page. Fader = velocity, [SEL] = step on / off, V-pot = the current
# layer (Note, Length, Roll, Delay, Velocity; [INC] / [DEC] to change; OPTION + V-pot = every
# step on the page), [SOLO] held + V-pot = chord, [ON] held + V-pot = that step's length,
# OPTION + [ON] = glide, V-pot push = show the step, Tab Scroll = page, CHANNEL -/+ = track,
# OPTION + [INC] / [DEC] = clip, [F1] = Settings page. [AUX6] cycles clip mode -> step editor
# -> off; the editor is a closed mode: [AUX6] is the only key that leaves it
# (controls._step_allows).
#
# The clip is the only storage (settings go in its name). The editor is split in three:
#   stepnotes.py  reading / writing the clip's notes, the edits, chords, key and scale
#   stepedit.py   (this file) entering / leaving, desk input, the Settings page
#   stepview.py   what the strips, LEDs, meters and the 2x40 show
#   stepdefs.py   the tables: scales, chords, grids, layers, lengths, rolls, settings
import time
from .settings import *
from .liveapi import notes_get, notes_remove, notes_add, notes_all, notes_replace_all
from .shared import _SHARED, _flag
from .stepdefs import *
from .drum import DRUM_LAYERS


class StepEditMixin(object):
    # ---- entering / leaving, following Live's clip, changing track ----
    def _step_enter(self):
        clip = self._step_clip()
        if clip is None:
            return
        _SHARED.step_prev_flip = _SHARED.flip
        if _SHARED.flip:
            self._set_flip(False)
        self._step_reset(clip)
        try:
            if clip.is_playing:
                pos = clip.playing_position - self._step_origin(clip)
                _SHARED.step_page = max(0, min(self._step_pages(clip) - 1,
                                               int(pos / self._step_len()) // STEP_PAGE))
        except Exception:
            pass
        self._set_mode(MODE_STEP)
        self._step_hello(clip)

    def _step_reset(self, clip):
        audio = _flag(clip, "is_audio_clip")
        _SHARED.step_grid = self._grid_from_clip(clip)
        _SHARED.step_key, _SHARED.step_scale = (0, CHROMATIC) if audio else self._step_guess_scale(clip)
        _SHARED.step_from_live = False
        if not audio and _flag(self.song(), "scale_mode"):     # Live 12's Scale Mode on: its key and scale
            found, name = self._live_scale()
            if found is not None:
                _SHARED.step_key, _SHARED.step_scale = found
                _SHARED.step_from_live = True
        _SHARED.step_lock = False
        _SHARED.step_marked = False
        _SHARED.drum_off = False
        _SHARED.drum_win = 0
        _SHARED.drum_focus = 0
        _SHARED.drum_cache = None
        saved = self._tag_read(clip)
        if saved is not None:                   # the clip carries its settings: use them
            _SHARED.step_key, _SHARED.step_scale = saved["key"], saved["scale"]
            _SHARED.step_grid, _SHARED.step_lock = saved["grid"], saved["lock"]
            _SHARED.step_deflen = saved["deflen"]
            _SHARED.step_defvel = saved["defvel"]
            _SHARED.drum_off = saved["drum_off"]
            _SHARED.step_from_live = False
            _SHARED.step_marked = True
            self._grid_to_clip(clip)
        elif not audio:
            try:
                empty = not notes_get(clip, -10000.0, 1e6)
            except Exception:
                empty = False
            if empty:                           # a new clip: store its settings right away
                self._tag_write(clip)
                _SHARED.step_marked = True
        _SHARED.step_page = 0
        _SHARED.step_sel = None
        _SHARED.step_mem = {}
        _SHARED.step_layer = L_LEN if self._drum_view() else L_NOTE   # (no Note layer for drums)
        _SHARED.step_clip_seen = clip
        _SHARED.step_cache = None
        if audio:
            self._audio_setup()                 # the lane kit, a lane on the faders

    def _step_hello(self, clip):
        if _flag(clip, "is_audio_clip"):
            self._audio_hello(clip)
            return
        self._drum_report()                     # (Log.txt: what the drum view sees)
        self._joy_message("STEP EDITOR: %s" % self._clip_title(clip),
                          "%s %s %s  ([F1]: settings)" % (
                              "Stored" if _SHARED.step_marked else "Live's" if _SHARED.step_from_live else "Guessed",
                              NOTE_NAMES[_SHARED.step_key], STEP_SCALES[_SHARED.step_scale][0]))
        self.log_message("DM1000HUI: step editor on %s, grid %s, %s %s" % (
            clip.name, STEP_GRIDS[_SHARED.step_grid][0], NOTE_NAMES[_SHARED.step_key],
            STEP_SCALES[_SHARED.step_scale][0]))

    def _step_left(self):
        # Called by _set_mode after the editor is left (any key): undo closed, flip restored.
        self._undo_close()
        if _SHARED.menu:                        # the menu's step groups go with the editor
            self._step_settings_closed()
            _SHARED.menu = False
        _SHARED.step_solo = {}
        _SHARED.lane_sel = None
        _SHARED.lane_assign = None
        _SHARED.step_on = {}
        if _SHARED.step_prev_flip and not _SHARED.flip:
            self._set_flip(True)
        _SHARED.step_prev_flip = False

    def _step_check_clip(self):
        # Live shows another clip: follow it (new guess), or wait for a clip.
        clip = self._step_clip()
        if clip == _SHARED.step_clip_seen:
            if clip is not None and _flag(clip, "is_audio_clip"):
                self._audio_keep_lane()         # (a lane removed: the Volume lane comes back)
            return
        self._undo_close()
        _SHARED.step_clip_seen = clip
        _SHARED.lane_assign = None
        _SHARED.lane_cache = {}
        _SHARED.lane_has = {}
        if self._lane_param(_SHARED.lane_sel) is None:
            _SHARED.lane_sel = None             # the new track has no such lane
        _SHARED.step_cache = None
        if clip is None:
            _SHARED.overlay_until = 0.0         # no clip here: show "Select a MIDI clip ..." at once
        if clip is not None:
            layer = _SHARED.step_layer
            self._step_reset(clip)
            if (layer in DRUM_LAYERS) or not self._drum_view():
                _SHARED.step_layer = layer      # (a drum clip never keeps the Note layer)
            self._step_hello(clip)

    def _step_track(self, d):
        # CHANNEL -/+: the previous / next track of the same kind (MIDI, or audio in the audio
        # view), in the same scene; group tracks are skipped. An empty slot there shows "Select
        # a clip ..." (INSERT makes one on a MIDI track).
        song = self.song()
        try:
            tracks = list(song.visible_tracks)
            cur = song.view.selected_track
            slot = self._step_slot()
            scene = list(cur.clip_slots).index(slot) if slot is not None else 0
        except Exception:
            return
        midi = not self._audio_view() if self._step_clip() is not None else _flag(cur, "has_midi_input")
        i = tracks.index(cur) if cur in tracks else -1
        j = i + d
        while 0 <= j < len(tracks):
            t = tracks[j]
            if _flag(t, "has_midi_input") == midi and not _flag(t, "is_foldable"):
                break
            j += d
        if not 0 <= j < len(tracks):
            return
        t = tracks[j]
        self._undo_close()
        try:
            song.view.selected_track = t
            slots = list(t.clip_slots)
            slot = slots[min(scene, len(slots) - 1)]
            song.view.highlighted_clip_slot = slot
            if slot.has_clip:
                song.view.detail_clip = slot.clip
        except Exception as e:
            self.log_message("DM1000HUI: track change failed: %s" % e)
        _SHARED.step_cache = None

    # ---- desk input in the editor ----
    def _step_turn(self, g, clicks):
        if _SHARED.lane_assign is not None:     # assigning an envelope lane: any V-pot scrolls the list
            self._lane_pick_turn(clicks)
            return
        if self._audio_view():
            self._audio_turn(g, clicks)
            return
        _SHARED.step_group = g // 4
        if g in _SHARED.step_solo:
            _SHARED.step_solo[g] = True         # turned while [SOLO] held: no single-note on release
            self._step_chord_turn(g, clicks)
            return
        if g in _SHARED.step_on:
            _SHARED.step_on[g] = True           # [ON] held + V-pot: that step's length
            self._step_edit(g, L_LEN, clicks, ("len", g))
            return
        if self._drum_on() and _SHARED.step_layer not in DRUM_LAYERS:
            _SHARED.step_layer = DRUM_LAYERS[0]
        layer = _SHARED.step_layer
        if _SHARED.option:                      # OPTION + V-pot: every step on the page
            for k, st in enumerate(self._step_page_data()):
                if st is not None and st["on"]:
                    self._step_edit(k, layer, clicks, ("all", layer))
            return
        self._step_edit(g, layer, clicks, (layer, g))

    def _step_knob(self, k, clicks):
        # Knob k under the display = the V-pot of cell k in the group of four shown.
        if _SHARED.lane_assign is not None:
            self._lane_pick_turn(clicks)
            return
        self._step_turn(_SHARED.step_group * 4 + k, clicks)

    def _step_button(self, g, port, down):
        if self._audio_view():
            self._audio_button(g, port, down)
            return
        if self._drum_on():
            if port in (P_SELECT, P_SOLO, P_MUTE):
                self._drum_button(g, port, down)    # the drum matrix
            elif port == P_REC:
                self._drum_rec(g, down)             # step details / copy step / slide
            return
        _SHARED.step_group = g // 4
        if port == P_SOLO:
            if down:
                _SHARED.step_solo[g] = False
                _SHARED.step_chord_view = g
            elif g in _SHARED.step_solo:
                if not _SHARED.step_solo.pop(g):
                    self._step_single(g)        # a plain [SOLO] press: back to one note
            self._send_names()
            return
        if port == P_MUTE:                      # [ON]: held + V-pot = that step's length
            if down:
                if _SHARED.option and _SHARED.lane_sel is not None:
                    self._lane_slide(g)         # OPTION + [ON] on a lock lane: slide
                elif _SHARED.option:
                    self._step_glide(g)         # OPTION + [ON]: glide
                else:
                    _SHARED.step_on[g] = False
            elif g in _SHARED.step_on:
                if not _SHARED.step_on.pop(g) and _SHARED.lane_sel is not None:
                    self._lane_unlock(g)        # a plain [ON] press on a lock lane: unlock
            return
        if down and port == P_SELECT:
            self._step_gate(g)

    def _step_push(self, g):
        if _SHARED.lane_assign is not None:     # assigning an envelope lane: enter / back / take
            self._lane_pick_push()
            return
        if self._audio_view() and not _SHARED.option:
            self._audio_reset(g)                # the audio view: push = back to the base / grid
            return                              # (OPTION + push: the step's details, below)
        abs_step = _SHARED.step_page * STEP_PAGE + g
        _SHARED.step_sel = None if _SHARED.step_sel == abs_step else abs_step

    def _step_layer_key(self, d):
        # [INC] / [DEC]: next / previous layer.
        if self._audio_view():                  # the audio view: the lane on the V-pots
            self._audio_pot_cycle(d)
            return
        if self._drum_on():
            self._drum_layer(d)
        else:
            _SHARED.step_layer = (_SHARED.step_layer + d) % len(LAYERS)
        _SHARED.overlay_until = 0.0
        self._undo_close()
        for inst in list(_SHARED.instances):
            inst._send_names()

    def _step_page_move(self, d):
        clip = self._step_clip()
        if clip is None:
            return
        pages = self._step_pages(clip)
        new = _SHARED.step_page + d
        if new < 0:
            return
        if new >= pages:
            again = _SHARED.lock_again
            now = time.time()
            if again and again[0] == "page+" and now - again[1] <= LOCK_AGAIN:
                _SHARED.lock_again = None
                self._step_extend(clip)
                pages = self._step_pages(clip)
                if new >= pages:
                    return
            else:
                _SHARED.lock_again = ("page+", now)
                self._joy_message("Last page", "Tab again: add 16 steps to the clip")
                return
        _SHARED.step_page = new
        _SHARED.step_cache = None
        self._undo_close()
        _SHARED.overlay_until = 0.0

    def _step_extend(self, clip, undo=True):
        add = STEP_PAGE * self._step_len()
        if undo:
            self._undo_touch(("extend",))
        try:
            if clip.looping:
                clip.loop_end = clip.loop_end + add
                if clip.end_marker < clip.loop_end:
                    clip.end_marker = clip.loop_end
            else:
                clip.end_marker = clip.end_marker + add
        except Exception as e:
            self.log_message("DM1000HUI: extend failed: %s" % e)
        if undo:
            self._undo_close()

    # ---- the editor's settings (the NOTES and STEPS groups of the [F1] menu, menu.py) ----
    def _step_settings_closed(self):
        # Settings changed in the menu: store them in the clip's name.
        if _SHARED.step_settings_dirty:
            _SHARED.step_settings_dirty = False
            clip = self._step_clip()
            self._tag_write(clip)
            now = (_SHARED.step_lock, _SHARED.step_key, _SHARED.step_scale)
            if self._diatonic() and now != _SHARED.step_settings_before:
                self._step_snap(clip)           # Lock on (or a new key / scale with it): snap

    def _step_setting_turn(self, field, clicks):
        # A setting of STEP_SETTINGS turned in the menu: one value per click event.
        short, name, field, count, wraps = [x for x in STEP_SETTINGS if x[2] == field][0]
        _SHARED.step_settings_dirty = True
        cur = int(getattr(_SHARED, field))
        d = 1 if clicks > 0 else -1
        if field == "step_defvel":              # (1-127: fast turns move further)
            d = clicks
        new = (cur + d) % count if wraps else max(0, min(count - 1, cur + d))
        setattr(_SHARED, field, bool(new) if field == "step_lock" else new)
        if field == "step_grid" and new != cur:
            self._step_grid_changed()
        if field == "step_lock" and new and not cur and self._diatonic():
            self._step_snap(self._step_clip())  # Lock switched on: snap the clip at once
            _SHARED.step_settings_before = (_SHARED.step_lock, _SHARED.step_key, _SHARED.step_scale)

    def _step_grid_changed(self):
        # A new grid: back to page 1, forget remembered steps, and set the clip's own grid.
        _SHARED.step_page = 0
        _SHARED.step_cache = None
        _SHARED.step_mem = {}
        clip = self._step_clip()
        if clip is not None:
            self._grid_to_clip(clip)
