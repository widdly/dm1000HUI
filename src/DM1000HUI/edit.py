# Delete / Duplicate (held keys) for tracks, devices, clips and scenes; folding groups.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class EditMixin(object):
    def _edit_mod(self):
        return "delete" if _SHARED.del_held else ("duplicate" if _SHARED.dup_held else None)

    def _track_edit(self, t, mod):
        # Delete / Duplicate held + [SEL]: the track.
        song = self.song()
        try:
            tracks, returns = list(song.tracks), list(song.return_tracks)
            name = t.name
            if t in tracks:
                if mod == "delete":
                    song.delete_track(tracks.index(t))
                    self._joy_message("Deleted track %s" % name, "Ctrl+Z in Live to undo")
                else:
                    song.duplicate_track(tracks.index(t))
                    self._joy_message("Duplicated track %s" % name, "")
            elif t in returns and mod == "delete":
                song.delete_return_track(returns.index(t))
                self._joy_message("Deleted return track %s" % name, "Ctrl+Z in Live to undo")
            else:
                self._joy_message("%s can't be %s from the desk" % (name, "deleted" if mod == "delete"
                                                                     else "duplicated"), "")
        except Exception as e:
            self.log_message("DM1000HUI: track %s failed: %s" % (mod, e))

    def _device_edit(self, mod, dev=None):
        # Delete held + [EFFECT] or a ROUTING slot: delete the device. (Live's script API has no
        # way to duplicate a device.)
        dev = dev if dev is not None else _SHARED.dev
        if dev is None:
            self._joy_message("No device selected", "")
            return
        if mod == "duplicate":
            self._joy_message("Live can't duplicate devices", "from a remote script")
            return
        if self._is_frozen(dev):
            self._frozen_message()
            return
        try:
            name = dev.name
            parent = dev.canonical_parent
            parent.delete_device(list(parent.devices).index(dev))
            _SHARED.slots = [None if d == dev else d for d in _SHARED.slots]
            if _SHARED.active_slot is not None and _SHARED.slots[_SHARED.active_slot] is None:
                _SHARED.active_slot = None
            self._joy_message("Deleted %s" % name, "Ctrl+Z in Live to undo")
        except Exception as e:
            self.log_message("DM1000HUI: device delete failed: %s" % e)

    def _vpot_edit(self, s, mod):
        # Delete / Duplicate held + V-pot press. Clip mode: delete / duplicate the clip. Device
        # and custom modes, Delete: clear the parameter's automation in the track's playing clip.
        if _SHARED.mode == MODE_CLIP:
            clip = self._detail_clip()
            if clip is None or getattr(clip, "is_arrangement_clip", False):
                self._joy_message("No Session clip selected", "")
                return
            if self._is_frozen(clip):
                self._frozen_message()
                return
            try:
                if mod == "delete":
                    name = clip.name
                    clip.canonical_parent.delete_clip()
                    self._joy_message("Deleted clip %s" % name, "Ctrl+Z in Live to undo")
                else:
                    self._clip_push(ClipParam("dupclip", "", ""))
            except Exception as e:
                self.log_message("DM1000HUI: clip %s failed: %s" % (mod, e))
            return
        if mod != "delete" or _SHARED.mode not in (MODE_DEVICE, MODE_CUSTOM) or _SHARED.flip:
            return
        p = self._mode_param(self._track(s), s)
        track = self._track_of(p)
        if p is None or track is None:
            return
        try:
            idx = track.playing_slot_index
            clip = track.clip_slots[idx].clip if idx >= 0 else None
        except Exception:
            clip = None
        if clip is None:
            self._joy_message("No clip playing on %s" % track.name, "(automation is cleared in the playing clip)")
            return
        try:
            clip.clear_envelope(p)
            self._joy_message("Cleared %s automation" % p.name, "in %s" % (clip.name or "the playing clip"))
        except Exception as e:
            self.log_message("DM1000HUI: clear automation failed: %s" % e)

    def _scene_edit(self, mod):
        song = self.song()
        try:
            scenes = list(song.scenes)
            i = scenes.index(song.view.selected_scene)
            if mod == "delete":
                song.delete_scene(i)
                self._joy_message("Deleted scene %d" % (i + 1), "Ctrl+Z in Live to undo")
            else:
                song.duplicate_scene(i)
                self._joy_message("Duplicated scene %d" % (i + 1), "")
        except Exception as e:
            self.log_message("DM1000HUI: scene %s failed: %s" % (mod, e))

    def _fold_turn(self, s, cw):
        # [SEL] held + its V-pot turned: unfold (clockwise) / fold a group track.
        t = self._track(s)
        if t is None or not _flag(t, "is_foldable"):
            self._joy_message("Not a group track", "")
            return
        try:
            t.fold_state = 0 if cw else 1
            self._joy_message("%s %s" % (t.name, "unfolded" if cw else "folded"), "")
        except Exception as e:
            self.log_message("DM1000HUI: fold failed: %s" % e)
