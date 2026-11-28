# The 16-track window (Live's red box), selection, and the strip keys [SEL] [ON] [SOLO] / arm.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class TracksMixin(object):
    def _tracks(self):
        song = self.song()
        return list(song.visible_tracks) + list(song.return_tracks) + [song.master_track]

    def _pinned(self):
        # Returns A.. then the master, shown on the right-hand strips when pinned. Keep at
        # least one strip free for ordinary tracks.
        song = self.song()
        return (list(song.return_tracks) + [song.master_track])[-(PAGE_SIZE - 1):]

    def _scroll_tracks(self):
        # The tracks the bank / channel buttons scroll through.
        return list(self.song().visible_tracks) if _SHARED.pin else self._tracks()

    def _scroll_width(self):
        return PAGE_SIZE - len(self._pinned()) if _SHARED.pin else PAGE_SIZE

    def _track(self, strip):
        if self._unit is None:
            return None
        g = self._unit + strip                      # strip number across the whole surface
        if _SHARED.pin:
            pinned = self._pinned()
            first = PAGE_SIZE - len(pinned)
            if g >= first:
                k = g - first
                return pinned[k] if k < len(pinned) else None
        tracks = self._scroll_tracks()
        i = _SHARED.base + g
        return tracks[i] if 0 <= i < len(tracks) else None

    def _set_base(self, n):
        top = max(0, len(self._scroll_tracks()) - 1)
        n = max(0, min(top, n))
        if n == _SHARED.base:
            return
        _SHARED.base = n
        for inst in list(_SHARED.instances):
            with inst.component_guard():
                inst._rebuild()

    def _clear_listeners(self):
        for obj, name, fn in self._track_listeners:
            try:
                getattr(obj, "remove_" + name + "_listener")(fn)
            except Exception:
                pass
        self._track_listeners = []

    def _listen(self, obj, name, fn):
        try:
            getattr(obj, "add_" + name + "_listener")(fn)
        except Exception:
            return                      # e.g. the master track has no mute/solo/arm
        self._track_listeners.append((obj, name, fn))

    def _show_red_box(self):
        if self._unit == 0:                  # only one instance draws the box
            try:
                if self._launch_on():           # the launcher: the 3 scenes it shows
                    self._c_instance.set_session_highlight(_SHARED.base, _SHARED.launch_scene,
                                                           self._scroll_width(), 3, False)
                else:
                    self._c_instance.set_session_highlight(_SHARED.base, 0, self._scroll_width(), 1, False)
            except Exception:
                pass

    def _rebuild(self):
        self._clear_listeners()
        _SHARED.base = max(0, min(_SHARED.base, len(self._scroll_tracks()) - 1))
        live_tracks = self._tracks()
        _SHARED.selected = [x for x in _SHARED.selected if x in live_tracks]
        for s in range(NUM_STRIPS):
            t = self._track(s)
            if t is None:
                continue
            self._listen(t, "name", self._send_names)
            self._listen(t.mixer_device.volume, "value", lambda s=s: self._param_changed(s))
            if getattr(t.mixer_device, "panning", None) is not None:
                self._listen(t.mixer_device.panning, "value", lambda s=s: self._param_changed(s))
            for sp in _sends(t)[:5]:
                self._listen(sp, "value", lambda s=s: self._param_changed(s))
            self._listen(t, "mute", lambda s=s: self._send_leds(s))
            self._listen(t, "solo", lambda s=s: self._send_leds(s))
            if _flag(t, "can_be_armed"):
                self._listen(t, "arm", lambda s=s: self._send_leds(s))
        self._show_red_box()
        self._send_all()

    def _selection(self):
        # One selected track only: Live's API can't set (or reliably follow) a multi-selection.
        return _SHARED.selected[:1] or [self.song().view.selected_track]

    def _show_selected(self):
        # Light the select LEDs for the current selection now, without waiting for Live.
        if self._unit is None or self._launch_on():
            return
        selection = self._selection()
        for st in range(NUM_STRIPS):
            tr = self._track(st)
            self._send_led(st, P_SELECT, tr is not None and tr in selection)

    def _on_selected(self):
        before = [self._led_state.get((st, P_SELECT)) for st in range(NUM_STRIPS)]
        self._on_selected_inner()
        changed = [(st, P_SELECT) for st in range(NUM_STRIPS)
                   if self._led_state.get((st, P_SELECT)) != before[st]]
        if changed and self._unit is not None:
            self._schedule_resync(changed)      # confirm them: the desk may hold its own SEL LED

    def _on_selected_inner(self):
        tracks = self._scroll_tracks()
        sel = self.song().view.selected_track
        self._last_sel = sel
        if sel not in _SHARED.selected:     # changed in Live itself: back to a single selection
            _SHARED.selected = [sel]
            self._send_all_leds()
        width = self._scroll_width()
        if sel in tracks:                    # pinned returns / master never scroll the window
            i = tracks.index(sel)
            if i < _SHARED.base:
                self._set_base(i)
                return
            if i >= _SHARED.base + width:
                self._set_base(i - width + 1)
                return
        self._send_all_leds()

    def _all_tracks(self):
        song = self.song()
        return list(song.tracks) + list(song.return_tracks)

    def _toggle_pin(self):
        if time.time() - _SHARED.pin_time < FLIP_DEBOUNCE:
            return                          # the DM1000 sends some keys on both ports
        _SHARED.pin_time = time.time()
        _SHARED.pin = not _SHARED.pin
        self.log_message("DM1000HUI: returns + master %s" %
                         ("pinned to the right strips" if _SHARED.pin else "scroll with the tracks"))
        for inst in list(_SHARED.instances):
            with inst.component_guard():
                inst._on_layout_changed()

    def _on_layout_changed(self):
        if self._unit is None:
            return
        self._last_rx = [None] * NUM_STRIPS
        self._rebuild()

    def _send_pin_led(self):
        if self._unit == 0:
            self._send_led(PIN_LED[0], PIN_LED[1], _SHARED.pin)

    def _solo_press(self, t):
        new = not _flag(t, "solo")
        if _SHARED.option:
            for tr in self._all_tracks():
                _set_flag(tr, "solo", new)
            return
        song = self.song()
        exclusive = _flag(song, "exclusive_solo")
        multi = _flag(t, "is_part_of_selection")
        for tr in self._all_tracks():
            if tr == t or (multi and _flag(tr, "is_part_of_selection")):
                _set_flag(tr, "solo", new)
            elif exclusive and _flag(tr, "solo"):
                _set_flag(tr, "solo", False)

    def _arm_press(self, t):
        new = not _flag(t, "arm")
        exclusive = _flag(self.song(), "exclusive_arm")
        multi = _flag(t, "is_part_of_selection")
        for tr in self.song().tracks:
            if not _flag(tr, "can_be_armed"):
                continue
            if tr == t or (multi and _flag(tr, "is_part_of_selection")):
                _set_flag(tr, "arm", new)
            elif exclusive and _flag(tr, "arm"):
                _set_flag(tr, "arm", False)

    def _toggle_mute(self, t):
        new = not _flag(t, "mute")
        for tr in (self._all_tracks() if _SHARED.option else [t]):
            _set_flag(tr, "mute", new)

    def _has_monitoring(self, t):
        return t is not None and _flag(t, "can_be_armed") and \
            getattr(t, "current_monitoring_state", None) is not None

    def _sel_held(self):
        now = time.time()
        return any(now - tm <= HELD_TIMEOUT for tm in _SHARED.held.values())

    def _on_press(self, zone, t, down):
        # [ON] on a track with monitoring mutes on release, so that holding [ON] and turning the
        # strip's V-pot can set the monitoring instead (then the release does not mute).
        # Returns True when handled here (other tracks mute on press as before).
        downs = self.__dict__.setdefault("_on_down", {})
        if down:
            if not self._has_monitoring(t):
                return False
            downs[zone] = [t, False]                # [track, V-pot turned]
            return True
        entry = downs.pop(zone, None)
        if entry is not None and not entry[1]:
            self._toggle_mute(entry[0])             # plain press: mute / unmute
        return entry is not None or self._has_monitoring(t)

    def _on_turn(self, s, delta):
        # V-pot turned while its [ON] is held: monitoring In / Auto / Off. True = consumed.
        entry = getattr(self, "_on_down", {}).get(s)
        if entry is None:
            return False
        entry[1] = True
        t = entry[0]
        try:
            new = max(0, min(2, t.current_monitoring_state + (1 if delta > 0 else -1)))
            for tr in [t]:
                if self._has_monitoring(tr):
                    tr.current_monitoring_state = new
            self._joy_message("%s: Monitor %s" % (self._name(t), MONITOR_NAMES[new]),
                              "hold [ON] + turn: In / Auto / Off")
        except Exception as e:
            self.log_message("DM1000HUI: monitoring change failed: %s" % e)
        return True

    def _toggle_detail(self):
        # Live's detail view: clip <-> device chain.
        try:
            view = Live.Application.get_application().view
            view.show_view("Detail/DeviceChain" if view.is_view_visible("Detail/Clip") else "Detail/Clip")
        except Exception as e:
            self.log_message("DM1000HUI: detail view toggle failed: %s" % e)

    def _press_select(self, zone, t):
        # SEL selects only that track (Live's API has no multi-selection). A [SEL] held down
        # is still a modifier for its own strip ([SEL] + V-pot: fold, [SEL] + [ON]: stop clips).
        mod = self._edit_mod()
        if mod:
            self._track_edit(t, mod)            # Delete / Duplicate held: the track
            return
        now = time.time()
        for h in [h for h, tm in _SHARED.held.items() if now - tm > HELD_TIMEOUT]:
            _SHARED.held.pop(h, None)              # a lost button-up must not stick forever
        try:
            again = self.song().view.selected_track == t
        except Exception:
            again = False
        if again:                                   # SEL on the selected track: clip <-> device view
            self._toggle_detail()
        _SHARED.selected = [t]
        _SHARED.held[(self, zone)] = now
        for inst in list(_SHARED.instances):
            inst._show_selected()
        self.song().view.selected_track = t

    def _track_of(self, obj):
        # The track a device / parameter / clip lives on (through racks), or None.
        for _ in range(16):
            if obj is None:
                return None
            if type(obj).__name__ == "Track" or hasattr(obj, "clip_slots"):
                return obj
            obj = getattr(obj, "canonical_parent", None)
        return None

    def _is_frozen(self, obj):
        return bool(getattr(self._track_of(obj), "is_frozen", False))

    def _frozen_message(self):
        self._joy_message("Frozen track: unfreeze it in Live to edit", "")

    def _name(self, obj):
        try:
            return obj.name if obj is not None else "-"
        except Exception:
            return "?"

    def _short(self, text, width):
        # Fit a name into `width` characters. Keeps a trailing number ("Param 12" -> "Pr12"),
        # shares the space between words ("Pan Amount" -> "PnAm", "Dry/Wet" -> "DrWt") and drops
        # vowels after each word's first letter when it has to shorten.
        text = "".join(c for c in (text or "") if 32 <= ord(c) < 127).strip()
        if len(text) <= width:
            return text.ljust(width)
        lead = ""                       # Live's default names start with the track number
        if text[:1].isdigit():
            while text[:1].isdigit() and len(lead) < width - 1:
                lead += text[0]
                text = text[1:]
            text = text.lstrip(" -_.")
        digits = ""
        while text and text[-1].isdigit() and len(digits) < width - 1 - len(lead):
            digits = text[-1] + digits
            text = text[:-1]
        room = width - len(digits) - len(lead)
        words = [w for w in "".join(c if c.isalnum() else " " for c in text).split() if w][:room]
        def squeeze(w, n):
            # Drop vowels after the first letter, from the right, only until the word fits.
            w = list(w)
            i = len(w) - 1
            while len(w) > n and i > 0:
                if w[i].lower() in "aeiou":
                    del w[i]
                i -= 1
            return "".join(w[:n])
        # Hand out the characters one at a time, left to right, to words that can use more.
        alloc = [0] * len(words)
        free = room
        while free > 0:
            given = False
            for i, w in enumerate(words):
                if free > 0 and alloc[i] < len(w):
                    alloc[i] += 1
                    free -= 1
                    given = True
            if not given:
                break
        out = "".join(squeeze(w, n) for w, n in zip(words, alloc) if n)
        return (lead + out + digits)[:width].ljust(width)
