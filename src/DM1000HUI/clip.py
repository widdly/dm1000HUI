# Clip mode: the clip in Live's Clip View on the V-pots (settings in clipparam.py).
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class ClipMixin(object):
    def _toggle_clip_mode(self):
        # [AUX6] cycles: clip mode (Live shows the Clip View) -> step editor (MIDI clips; an empty
        # slot on a MIDI track first gets INSERT's clip-length menu) -> back to the previous mode.
        if _SHARED.mode == MODE_STEP:
            back = _SHARED.prev_mode
            self._set_mode(back if back not in (MODE_CLIP, MODE_STEP) + PATCH_MODES else MODE_PAN)
            return
        if _SHARED.mode == MODE_CLIP and _SHARED.new_clip is None:
            if self._step_clip() is not None:
                self._step_enter()
                return
            track = self.song().view.selected_track
            if self._detail_clip() is None and _flag(track, "has_midi_input"):
                slot, why = self._new_clip_slot()
                if slot is not None:
                    self._new_clip_open()
                    if _SHARED.new_clip is not None:
                        _SHARED.new_clip["edit"] = True     # then straight into the editor
                    return
        if _SHARED.mode == MODE_CLIP:
            _SHARED.new_clip = None
            back = _SHARED.prev_mode
            self._set_mode(back if back not in (MODE_CLIP,) + PATCH_MODES else MODE_PAN)
            return
        _SHARED.prev_mode = _SHARED.mode
        _SHARED.clip_seen = None
        self._set_mode(MODE_CLIP)
        try:
            Live.Application.get_application().view.show_view("Detail/Clip")
            clip = self.song().view.detail_clip
            if clip is not None:
                clip.view.show_loop()
        except Exception:
            pass

    def _detail_clip(self):
        try:
            clip = self.song().view.detail_clip
            clip.name
            return clip
        except Exception:
            return None

    def _check_clip_changed(self):
        # Another clip in the Clip View: say which, and refresh what the strips show.
        clip = self._detail_clip()
        if clip == _SHARED.clip_seen:
            return
        _SHARED.clip_seen = clip
        quiet = _SHARED.browse is not None or time.time() < _SHARED.browse_quiet
        if clip is not None and not quiet:
            try:
                track = clip.canonical_parent.canonical_parent.name
            except Exception:
                track = ""
            self._joy_message("%s: %s" % (track, clip.name or "(clip)"),
                              "%s clip" % ("Audio" if getattr(clip, "is_audio_clip", False) else "MIDI"))
        for inst in list(_SHARED.instances):
            inst._send_names()

    def _show_clip_group(self, g):
        if _SHARED.clip_group != g // 4:
            _SHARED.clip_group = g // 4
        _SHARED.overlay_until = 0.0

    def _clip_push(self, p):
        if p is None:
            return
        try:
            p.push()
            if p.key in ("quantize", "duplicate", "crop", "clear", "dupclip"):
                self._joy_message("%s %s" % ({"quantize": "Quantized to", "duplicate": "Loop duplicated",
                                              "crop": "Clip cropped", "clear": "Envelopes cleared",
                                              "dupclip": "Clip duplicated below"}[p.key],
                                             p.str_for_value(p.value) if p.key == "quantize" else ""), "")
        except Exception as e:
            self.log_message("DM1000HUI: clip %s failed: %s" % (p.key, e))

    def _clip_edit_key(self, port):
        # Clip mode: BYPASS = clip on/off. ASSIGN = find a sample / clip for the selected slot,
        # COMPARE = try samples as you turn (each loads into the slot), INSERT = a new clip: on a
        # MIDI track the clip-length menu (see _new_clip_*), on other tracks browse for a sample
        # to go in the first empty slot below.
        song = self.song()
        was_menu = _SHARED.new_clip is not None
        self._new_clip_cancel()                 # any Insert-page key closes the length menu
        if port == PE_BYPASS:
            clip = self._detail_clip()
            if clip is not None:
                clip.muted = not clip.muted
            return
        key = {PE_ASSIGN: "assign", PE_INSERT: "insert", PE_COMPARE: "compare"}[port]
        br = _SHARED.browse
        self._browse_stop()
        if br is not None and br.get("key") == key:
            return                              # the same key again: done
        track = song.view.selected_track
        if _flag(track, "is_foldable"):
            self._joy_message("Group tracks can't hold clips", "")
            return
        slot = song.view.highlighted_clip_slot
        slots = list(getattr(track, "clip_slots", []) or [])
        if slot is None or slot not in slots:
            self._joy_message("Select a clip slot in the Session View", "")
            return
        if key == "insert" and _flag(track, "has_midi_input"):
            if not was_menu:                    # (INSERT again: just closed it)
                self._new_clip_open()
            return
        if key == "insert":
            below = [s for s in slots[slots.index(slot) + 1:] if not s.has_clip]
            if not below:
                self._joy_message("No empty slot below on this track", "")
                return
            slot = below[0]
        self._browse_start("clip", key, slot)

    # ---- INSERT on a MIDI track: a clip-length menu, then a new empty clip ----
    # Turn a V-pot (or a knob under the display): 1-16 bars, or 1-16 beats while ALT/FINE is held.
    # Push: the clip is created in the selected slot if it is empty, else in the next empty slot
    # below. INSERT again, another Insert-page key or a mode change: cancel.
    def _new_clip_slot(self):
        # (slot, None) for the new clip, or (None, reason).
        song = self.song()
        track = song.view.selected_track
        if _flag(track, "is_foldable"):
            return None, "Group tracks can't hold clips"
        slots = list(getattr(track, "clip_slots", []) or [])
        slot = song.view.highlighted_clip_slot
        if slot is None or slot not in slots:
            return None, "Select a clip slot in the Session View"
        free = [s for s in slots[slots.index(slot):] if not s.has_clip]
        if not free:
            return None, "No empty slot here or below"
        return free[0], None

    def _new_clip_open(self):
        slot, why = self._new_clip_slot()
        if slot is None:
            self._joy_message(why, "")
            return
        n, beats = _SHARED.new_clip_len
        _SHARED.new_clip = {"n": n, "beats": beats}
        _SHARED.overlay_until = 0.0

    def _new_clip_cancel(self):
        _SHARED.new_clip = None

    def _new_clip_turn(self, step):
        menu = _SHARED.new_clip
        menu["n"] = max(1, min(NEW_CLIP_MAX, menu["n"] + step))
        menu["beats"] = bool(_SHARED.alt)       # ALT/FINE held while turning: beats
        _SHARED.new_clip_len = (menu["n"], menu["beats"])

    def _new_clip_beats(self, menu):
        # The length in Live's beats (quarter notes): bars follow the time signature.
        song = self.song()
        if menu["beats"]:
            return menu["n"] * 4.0 / song.signature_denominator
        return menu["n"] * 4.0 * song.signature_numerator / song.signature_denominator

    def _new_clip_label(self, menu):
        unit = "beat" if menu["beats"] else "bar"
        return "%d %s%s" % (menu["n"], unit, "" if menu["n"] == 1 else "s")

    def _new_clip_lines(self):
        menu = _SHARED.new_clip
        slot, why = self._new_clip_slot()
        if slot is None:
            where = why
        else:
            song = self.song()
            here = slot == song.view.highlighted_clip_slot
            try:
                n = list(song.view.selected_track.clip_slots).index(slot) + 1
            except Exception:
                n = 0
            where = "slot %d%s" % (n, "" if here else " (next free)")
        return (("NEW MIDI CLIP: %s" % self._new_clip_label(menu))[:40],
                ("%s  %s" % (where, "push:play OPT:no" if _SHARED.new_clip_play else "push:make OPT:play"))[:40]
                if slot is not None else where[:40])

    def _new_clip_create(self):
        menu = _SHARED.new_clip
        _SHARED.new_clip = None
        slot, why = self._new_clip_slot()
        if slot is None:
            self._joy_message(why, "")
            return
        song = self.song()
        play = _SHARED.new_clip_play != bool(_SHARED.option)    # OPTION + push: the other way
        try:
            slot.create_clip(self._new_clip_beats(menu))
            song.view.highlighted_clip_slot = slot
            song.view.detail_clip = slot.clip
            if play:
                slot.fire()                     # (Live's global launch quantization)
            self._joy_message("New %s MIDI clip%s" % (self._new_clip_label(menu), " - playing" if play else ""), "")
            self.log_message("DM1000HUI: new MIDI clip, %s%s" % (self._new_clip_label(menu), ", launched" if play else ""))
            if menu.get("edit"):
                self._step_enter()
        except Exception as e:
            self.log_message("DM1000HUI: new clip failed: %s" % e)
            self._joy_message("Couldn't create the clip", "")

    def _show_loaded_clip(self):
        # A sample just loaded into a slot: make its new clip the one in the Clip View (and so the
        # one clip mode controls). Gives up after 3 s (e.g. it went into the Arrangement instead).
        pending = _SHARED.show_slot
        if pending is None:
            return
        slot, until, fire, old = pending
        try:
            if slot.has_clip and slot.clip != old:      # the new clip is in (not the one replaced)
                _SHARED.show_slot = None
                if fire:
                    try:                                # carry on where the old one was (as Push)
                        slot.fire(force_legato=True, launch_quantization=Live.Song.Quantization.q_no_q)
                    except Exception:
                        slot.clip.fire()
                song = self.song()
                if song.view.highlighted_clip_slot != slot:
                    song.view.highlighted_clip_slot = slot
                song.view.detail_clip = slot.clip
                slot.clip.view.show_loop()
                return
        except Exception:
            _SHARED.show_slot = None
            return
        if time.time() > until:
            _SHARED.show_slot = None

    def _empty_slot_info(self):
        # (track name, scene label) when the selected slot on the selected track is empty
        try:
            song = self.song()
            slot = song.view.highlighted_clip_slot
            track = song.view.selected_track
            slots = list(track.clip_slots)
            if slot is None or slot not in slots or slot.has_clip:
                return None
            i = slots.index(slot)
            scene = list(song.scenes)[i]
            return track.name, (scene.name.strip() or "Scene %d" % (i + 1))
        except Exception:
            return None

    def _clip_step(self, step, skip_empty):
        # [INC] / [DEC] in clip mode: the next / previous slot on the selected track (Session).
        song = self.song()
        try:
            track = song.view.selected_track
            slots = list(track.clip_slots)
            scenes = list(song.scenes)
        except Exception:
            return
        if not slots:
            self._joy_message("No clip slots on this track", "")
            return
        cur = song.view.highlighted_clip_slot
        i = slots.index(cur) if cur in slots else 0
        j = i + step
        while 0 <= j < len(slots) and skip_empty and not slots[j].has_clip:
            j += step
        if not 0 <= j < len(slots):
            self._joy_message("%s clip slot of %s" % ("Last" if step > 0 else "First", track.name), "")
            return
        try:
            song.view.selected_scene = scenes[j]        # moves the selected slot on this track
            if slots[j].has_clip:
                song.view.detail_clip = slots[j].clip
                slots[j].clip.view.show_loop()
            Live.Application.get_application().view.show_view("Detail/Clip")
        except Exception as e:
            self.log_message("DM1000HUI: clip select failed: %s" % e)
        _SHARED.overlay_until = 0.0
        for inst in list(_SHARED.instances):
            inst._send_names()

    def _clip_lines(self):
        empty = self._empty_slot_info()
        if empty is not None:
            return ("%s: %s (empty)" % empty, "ASSIGN: load a sample  INSERT: add below")
        if self._detail_clip() is None:
            return ("No clip", "Select a clip in Live")
        top, bottom = "", ""
        for p in self._lcd_params():
            top += self._short(p.name, 9) + " "
            bottom += self._short(p.str_for_value(p.value), 9) + " "
        return (top, bottom)
