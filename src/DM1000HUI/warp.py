# Step editor, part 8: Nudge in the audio view, with the clip's warp markers. Nudge is one more
# choice of the V-pot lane ([INC] / [DEC] after the envelope lanes): turning a step's V-pot moves
# the warp marker at the step's start, so the hit there plays earlier / later.
# A step's marker is the one within WARP_NEAR of a step of its grid line; one is added on the grid
# line if missing (where the audio already is, so nothing moves), and so are the markers of the
# steps either side, which hold the rest of the clip in place. A step's nudge is its marker's
# distance from the grid line, kept within WARP_MAX of a step (beyond half a step the hit would
# belong to the next step). OPTION + V-pot: every step of the page at the same place in the beat
# (V-pot 2 or 4: swing). V-pot push: the marker back on the grid line. Only added markers and
# failures are logged. The Live calls are in liveapi.py.
import time
from .settings import *
from .shared import _SHARED, _flag
from .stepdefs import *
from .liveapi import warp_list, warp_add, warp_move

WARP_LAYERS = ("nudge",)
WARP_CLICK = 1.0 / 64       # V-pot: beats a click
WARP_CLICK_ALT = 1.0 / 256  # ALT held
WARP_MAX = 0.48             # the furthest a marker moves from its grid line, in steps
WARP_NEAR = 0.49            # a marker this close to a grid line (in steps) is that step's marker
WARP_GAP = 0.02             # the closest a marker comes to the next one, in steps
WARP_CACHE = 0.05           # seconds the markers read are kept (the display reads them per strip)
WARP_NAMES = {"nudge": "Nudge"}


class AudioWarpMixin(object):
    # ---- reading ----
    def _warp_markers(self, clip):
        c = _SHARED.warp_cache
        now = time.time()
        if c is not None and c[0] == clip and now - c[1] < WARP_CACHE:
            return c[2]
        try:
            marks = warp_list(clip)
        except Exception:
            marks = []
        _SHARED.warp_cache = (clip, now, marks)
        return marks

    def _warp_grid(self, clip, s):
        return self._step_origin(clip) + s * self._step_len()

    def _warp_find(self, clip, s):
        # The beat_time of step s's marker, or None.
        t = self._warp_grid(clip, s)
        near = WARP_NEAR * self._step_len()
        best = None
        for b, _ in self._warp_markers(clip):
            if abs(b - t) <= near and (best is None or abs(b - t) < abs(best - t)):
                best = b
        return best

    def _warp_nudge(self, clip, s):
        # Step s's nudge in beats (0.0 with no marker).
        b = self._warp_find(clip, s)
        return 0.0 if b is None else b - self._warp_grid(clip, s)

    def _warp_value(self, layer, g):
        # Page step g's nudge in beats.
        clip = self._step_clip()
        if clip is None:
            return 0.0
        return self._warp_nudge(clip, _SHARED.step_page * STEP_PAGE + g)

    def _warp_ms(self, beats):
        try:
            tempo = float(self.song().tempo)
        except Exception:
            tempo = 120.0
        return int(round(beats * 60000.0 / tempo))

    def _warp_text(self, layer, g, n):
        # The value in n characters: "+8ms", "-23", "0ms"; "--" on an unwarped clip.
        clip = self._step_clip()
        if clip is None or not _flag(clip, "warping"):
            return "--"
        ms = self._warp_ms(self._warp_value(layer, g))
        text = "%+d" % ms if ms else "0"
        return text + "ms" if len(text) + 2 <= n else text[:n]

    def _warp_ring(self, layer, g):
        span = self._step_len() * WARP_MAX
        return max(0.0, min(1.0, 0.5 + 0.5 * self._warp_value(layer, g) / span))

    # ---- writing ----
    def _warp_ready(self, clip):
        if clip is None:
            return False
        if not _flag(clip, "warping"):
            self._joy_message("Not warped: no Nudge", "switch Warp on in Live's Clip View")
            return False
        return True

    def _warp_mark(self, clip, s, added):
        # Step s's marker, added on its grid line if missing. Its beat_time, or None.
        b = self._warp_find(clip, s)
        if b is not None:
            return b
        t = self._warp_grid(clip, s)
        if warp_add(clip, t):
            _SHARED.warp_cache = None
            added.append(s + 1)
            return t
        return None

    def _warp_shift(self, clip, s, beats, added):
        # Move step s's marker by beats (within WARP_MAX of its grid line, and short of the
        # markers either side), the steps either side anchored first. True if it moved.
        for n in (s - 1, s + 1):
            self._warp_mark(clip, n, added)
        b = self._warp_mark(clip, s, added)
        if b is None:
            return False
        step = self._step_len()
        t = self._warp_grid(clip, s)
        lo, hi = t - WARP_MAX * step, t + WARP_MAX * step
        for m, _ in self._warp_markers(clip):
            if m < b - 1e-9:
                lo = max(lo, m + WARP_GAP * step)
            elif m > b + 1e-9:
                hi = min(hi, m - WARP_GAP * step)
        new = max(lo, min(hi, b + beats))
        if abs(new - b) < 1e-9:
            return False
        warp_move(clip, b, new - b)
        _SHARED.warp_cache = None
        return True

    def _warp_turn(self, layer, g, clicks):
        # V-pot on Nudge (OPTION: every step of the page at the same place in the beat).
        clip = self._step_clip()
        if not self._warp_ready(clip) or self._step(g) is None:
            return
        _SHARED.step_group = g // 4
        first = _SHARED.step_page * STEP_PAGE
        total = self._step_total(clip)
        if _SHARED.option:
            step = self._step_len()
            per = max(1, int(round(1.0 / step))) if step < 1 else 1
            steps = [first + k for k in range(STEP_PAGE)
                     if (first + k) % per == (first + g) % per and first + k < total]
            key = ("warp all", g % per)
        else:
            steps = [first + g]
            key = ("warp", g)
        beats = clicks * (WARP_CLICK_ALT if _SHARED.alt else WARP_CLICK)
        self._undo_touch(key)
        added = []
        try:
            for s in steps:
                self._warp_shift(clip, s, beats, added)
        except Exception as e:
            self.log_message("DM1000HUI: warp nudge step %d failed: %s" % (first + g + 1, e))
            self._joy_message("Warp marker edit failed", str(e)[:40])
            return
        if added:
            self.log_message("DM1000HUI: warp nudge step %d: markers added at steps %s" % (first + g + 1, added))
        _SHARED.overlay_until = 0.0

    def _warp_reset(self, layer, g):
        # V-pot push on Nudge: that step's marker back on its grid line.
        clip = self._step_clip()
        if not self._warp_ready(clip):
            return
        s = _SHARED.step_page * STEP_PAGE + g
        b = self._warp_find(clip, s)
        t = self._warp_grid(clip, s)
        if b is None or abs(b - t) < 1e-9:
            self._joy_message("Step %d: on the grid already" % (s + 1), "")
            return
        self._undo_touch(("warp reset", s))
        try:
            warp_move(clip, b, t - b)
        except Exception as e:
            self.log_message("DM1000HUI: warp reset step %d failed: %s" % (s + 1, e))
        _SHARED.warp_cache = None
        self._undo_close()
        self._joy_message("Nudge step %d: back on the grid" % (s + 1), "")
