# Clip mode's launcher view (OPTION + [AUX6]): the strips' [SEL], [SOLO] and [ON] are a grid of
# clip slots, 3 scenes x 16 tracks (the tracks on the faders). A press launches the slot with
# Live's global launch quantization and selects it (its clip goes on the V-pots, as in clip
# mode); an empty slot stops its track, or records a new clip there when the track is armed.
# ALT + press: select only. OPTION + press: launch that slot's scene. Tab Scroll moves the
# scenes shown; CHANNEL / BANK move the tracks as usual. LEDs: lit = clip, slow blink = playing,
# fast blink = queued or recording. The 2x40 shows the scenes shown and the selected slot.
from .settings import *
from .shared import _SHARED, _flag

LAUNCH_ROWS = (P_SELECT, P_SOLO, P_MUTE)    # scene rows, top to bottom
LAUNCH_SLOW = 5             # ticks per half blink: playing
LAUNCH_FAST = 2             # ticks per half blink: queued / recording


class LauncherMixin(object):
    def _launch_on(self):
        return _SHARED.mode == MODE_CLIP and _SHARED.launcher

    def _launch_toggle(self):
        # OPTION + [AUX6]: the launcher on / off (from another mode: clip mode with the launcher).
        if _SHARED.mode == MODE_STEP:
            return
        if _SHARED.mode != MODE_CLIP:
            self._toggle_clip_mode()
            if _SHARED.mode != MODE_CLIP:
                return
            _SHARED.launcher = True
        else:
            _SHARED.launcher = not _SHARED.launcher
        self._launch_refresh()
        if _SHARED.launcher:
            self._joy_message("CLIP LAUNCHER: SEL/SOLO/ON = 3 scenes", "OPTION+AUX6: back to clip settings")

    def _launch_refresh(self):
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._send_all_leds()
                inst._send_names()
                inst._show_red_box()            # Live's red box: 16 x 3 in the launcher

    def _launch_slot(self, s, row):
        # The clip slot of strip s in scene row 0-2, or None.
        t = self._track(s)
        if t is None:
            return None
        try:
            slots = list(t.clip_slots)
        except Exception:
            return None
        i = _SHARED.launch_scene + row
        return slots[i] if 0 <= i < len(slots) else None

    def _launch_press(self, s, port):
        row = LAUNCH_ROWS.index(port)
        slot = self._launch_slot(s, row)
        if slot is None:
            return
        song = self.song()
        t = self._track(s)
        i = _SHARED.launch_scene + row
        empty = not slot.has_clip
        try:
            if _SHARED.option:                  # OPTION: the whole scene
                song.scenes[i].fire()
                self._joy_message("Scene %d launched" % (i + 1), "")
                return
            if not _SHARED.alt:                 # ALT: select only
                slot.fire()
        except Exception as e:
            self.log_message("DM1000HUI: launch failed: %s" % e)
        self._launch_select(t, slot)
        if not _SHARED.alt and empty:
            self._joy_message("%s: %s" % (t.name, "recording" if _flag(t, "arm") else "stopped"), "")

    def _launch_select(self, t, slot):
        song = self.song()
        try:
            song.view.selected_track = t
            song.view.highlighted_clip_slot = slot
            if slot.has_clip:
                song.view.detail_clip = slot.clip
        except Exception:
            pass

    def _launch_lit(self, slot):
        # The LED of a slot now: lit = clip, blinking slow = playing, fast = queued / recording.
        if slot is None:
            return False
        slow = (self._tick // LAUNCH_SLOW) % 2 == 0
        fast = (self._tick // LAUNCH_FAST) % 2 == 0
        try:
            if slot.has_clip:
                clip = slot.clip
                if _flag(clip, "is_recording") or _flag(clip, "is_triggered"):
                    return fast
                if _flag(clip, "is_playing"):
                    return slow
                return True
            return fast if _flag(slot, "is_triggered") else False
        except Exception:
            return False

    def _launch_leds(self, s):
        for row, port in enumerate(LAUNCH_ROWS):
            lit = self._launch_lit(self._launch_slot(s, row))
            self._send_led(s, port, (not lit) if port == P_MUTE else lit)   # (mute LED = inverse of [ON])
        t = self._track(s)
        self._send_led(s, P_REC, t is not None and _flag(t, "can_be_armed") and _flag(t, "arm"))

    def _launch_scroll(self, d):
        # Tab Scroll: the scenes shown, one scene per click.
        try:
            n = len(self.song().scenes)
        except Exception:
            n = 1
        _SHARED.launch_scene = max(0, min(max(0, n - len(LAUNCH_ROWS)), _SHARED.launch_scene + d))
        _SHARED.overlay_until = 0.0
        for inst in list(_SHARED.instances):
            inst._show_red_box()

    def _launch_lines(self):
        song = self.song()
        try:
            n = len(song.scenes)
        except Exception:
            n = 0
        first = _SHARED.launch_scene + 1
        top = "LAUNCH scenes %d-%d of %d" % (first, min(n, first + 2), n)
        slot = None
        try:
            t = song.view.selected_track
            slot = song.view.highlighted_clip_slot
            i = list(t.clip_slots).index(slot) + 1
        except Exception:
            t, i = None, 0
        if t is None or slot is None:
            return (top[:40], "")
        if slot.has_clip:
            clip = slot.clip
            state = "rec" if _flag(clip, "is_recording") else "play" if _flag(clip, "is_playing") else ""
            bottom = "%s %d: %s %s" % (self._short(t.name, 8), i, clip.name, state)
        else:
            bottom = "%s %d: empty%s" % (self._short(t.name, 8), i, " (armed)" if _flag(t, "arm") else "")
        return (top[:40], bottom[:40])
