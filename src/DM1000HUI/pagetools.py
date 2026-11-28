# Step editor, part 5: the page tools (the PAGE group of the [F1] menu) and Page follow.
# Copy (SELECT under the knob): the page's notes and locks onto the next page, extending the clip
# if needed. Rotate (turn): the page's notes and locks one step left / right per click, wrapping
# round inside the page. Octave (turn): the page's notes up / down 12. Clear (SELECT): the
# page's notes (its locks stay: OPTION + ROUTING unlocks a page). Each tool use is one undo step.
# Page follow (STEPS group): while the clip plays, the editor shows the page playing.
import math
from .settings import *
from .liveapi import notes_get, notes_remove, notes_add, notes_all, notes_replace_all
from .shared import _SHARED, _flag
from .stepdefs import *

PAGE_TOOLS = ("pg_copy", "pg_rotate", "pg_octave", "pg_clear")
PAGE_TOOL_NAMES = {"pg_copy": ("Copy", "Copy page"), "pg_rotate": ("Rot", "Rotate"),
                   "pg_octave": ("Oct", "Octave"), "pg_clear": ("Clr", "Clear pg")}


class StepPageMixin(object):
    def _page_range(self, clip, page=None):
        # (start time, length) of a page in the clip.
        step = self._step_len()
        page = _SHARED.step_page if page is None else page
        return self._step_origin(clip) + page * STEP_PAGE * step, STEP_PAGE * step

    def _page_notes(self, clip, t0, span):
        if _flag(clip, "is_audio_clip"):
            return []                           # (the audio view: envelope steps only)
        try:
            return [tuple(n) for n in notes_get(clip, t0, span)]
        except Exception:
            return []

    def _page_put(self, clip, t0, span, notes):
        # Replace the notes starting in [t0, t0 + span) with notes.
        if _flag(clip, "is_audio_clip"):
            return
        notes_remove(clip, t0, span)
        notes_add(clip, notes)

    # ---- the menu items ----
    def _page_tool_text(self, item):
        clip = self._step_clip()
        if clip is None:
            return "-"
        if item == "pg_copy":
            return "SEL>p%d" % (_SHARED.step_page + 2)
        if item == "pg_clear":
            return "SEL:p%d" % (_SHARED.step_page + 1)
        return "turn"

    def _page_tool_turn(self, item, d):
        if item == "pg_rotate":
            self._page_rotate(d)
        elif item == "pg_octave":
            self._page_octave(d)
        else:
            self._joy_message("%s: press the SELECT key" % PAGE_TOOL_NAMES[item][1], "under the knob")

    def _page_tool_enter(self, item):
        if item == "pg_copy":
            self._page_copy()
        elif item == "pg_clear":
            self._page_clear()
        else:
            self._joy_message("%s: turn the knob" % PAGE_TOOL_NAMES[item][1], "")

    def _page_done(self, text):
        self._undo_close()
        _SHARED.step_cache = None
        _SHARED.step_mem = {}
        _SHARED.lane_cache = {}
        _SHARED.lane_has = {}
        self._joy_message(text, "Ctrl+Z in Live undoes it")

    # ---- the tools ----
    def _page_copy(self):
        clip = self._step_clip()
        if clip is None:
            return
        key = ("page copy", _SHARED.step_page)
        self._undo_touch(key)
        if _SHARED.step_page + 1 >= self._step_pages(clip):
            self._step_extend(clip, undo=False)    # (in the same undo step)
        t0, span = self._page_range(clip)
        notes = [(n[0], n[1] + span) + tuple(n[2:]) for n in self._page_notes(clip, t0, span)]
        try:
            self._page_put(clip, t0 + span, span, notes)
        except Exception as e:
            self.log_message("DM1000HUI: page copy failed: %s" % e)
        first = _SHARED.step_page * STEP_PAGE
        self._page_locks(key, lambda s: s + STEP_PAGE if first <= s < first + STEP_PAGE else None,
                         keep_old=True)
        self._page_done("Page %d copied to page %d" % (_SHARED.step_page + 1, _SHARED.step_page + 2))

    def _page_rotate(self, d):
        clip = self._step_clip()
        if clip is None:
            return
        key = ("page rotate", _SHARED.step_page)
        self._undo_touch(key)
        t0, span = self._page_range(clip)
        shift = d * self._step_len()
        notes = []
        for n in self._page_notes(clip, t0, span):
            t = t0 + (n[1] - t0 + shift) % span
            notes.append((n[0], t) + tuple(n[2:]))
        try:
            self._page_put(clip, t0, span, notes)
        except Exception as e:
            self.log_message("DM1000HUI: page rotate failed: %s" % e)
        first = _SHARED.step_page * STEP_PAGE
        self._page_locks(key, lambda s: first + (s - first + d) % STEP_PAGE
                         if first <= s < first + STEP_PAGE else None, keep_old=False)
        _SHARED.step_cache = None
        _SHARED.step_mem = {}
        self._joy_message("Page %d rotated %s" % (_SHARED.step_page + 1, "right" if d > 0 else "left"),
                          "Ctrl+Z in Live undoes it")

    def _page_octave(self, d):
        clip = self._step_clip()
        if clip is None:
            return
        t0, span = self._page_range(clip)
        old = self._page_notes(clip, t0, span)
        if not old:
            return
        if any(not 0 <= n[0] + 12 * d <= 127 for n in old):
            self._joy_message("Page %d: no room to go %s" % (_SHARED.step_page + 1, "up" if d > 0 else "down"), "")
            return
        self._undo_touch(("page octave", _SHARED.step_page))
        try:
            self._page_put(clip, t0, span, [(n[0] + 12 * d,) + tuple(n[1:]) for n in old])
        except Exception as e:
            self.log_message("DM1000HUI: page octave failed: %s" % e)
        _SHARED.step_cache = None
        _SHARED.step_mem = {}
        low = min(n[0] for n in old) + 12 * d
        self._joy_message("Page %d %s an octave (lowest %s)" % (
            _SHARED.step_page + 1, "up" if d > 0 else "down", NOTE_NAMES[low % 12] + str(low // 12 - 2)),
            "Ctrl+Z in Live undoes it")

    def _page_clear(self):
        clip = self._step_clip()
        if clip is None:
            return
        key = ("page clear", _SHARED.step_page)
        self._undo_touch(key)
        if _flag(clip, "is_audio_clip"):        # the audio view: the page's envelope steps
            first = _SHARED.step_page * STEP_PAGE
            for k in range(len(self._lanes())):
                if self._lane_param(k) is None:
                    continue
                data = self._lane_read(k)
                page = [s for s in data["locks"] if first <= s < first + STEP_PAGE]
                if page:
                    locks = dict((s, v) for s, v in data["locks"].items() if s not in page)
                    self._lane_change(k, locks, set(data["slides"]) - set(page), page, key)
            self._page_done("Page %d cleared (envelope steps)" % (_SHARED.step_page + 1))
            return
        t0, span = self._page_range(clip)
        try:
            notes_remove(clip, t0, span)
        except Exception as e:
            self.log_message("DM1000HUI: page clear failed: %s" % e)
        self._page_done("Page %d cleared (locks kept)" % (_SHARED.step_page + 1))

    def _page_locks(self, key, move, keep_old):
        # Move / copy the locks of every lane on this track: move(step) = its new step, or None
        # for a step the tool does not touch. keep_old: copy (the old steps keep their locks).
        for k, p in enumerate(self._lanes()):
            if self._lane_param(k) is None:
                continue
            data = self._lane_read(k)
            locks, slides = dict(data["locks"]), set(data["slides"])
            moved = [(s, move(s)) for s in sorted(data["locks"]) if move(s) is not None]
            area = set(t for t in (move(s) for s in range(_SHARED.step_page * STEP_PAGE,
                                                          (_SHARED.step_page + 1) * STEP_PAGE))
                       if t is not None)
            if not moved and not any(s in locks for s in area):
                continue
            if not keep_old:
                for s, t in moved:
                    locks.pop(s, None)
                    slides.discard(s)
            for t in area:                      # the target steps start unlocked
                locks.pop(t, None)
                slides.discard(t)
            for s, t in moved:
                locks[t] = data["locks"][s]
                if s in data["slides"]:
                    slides.add(t)
            changed = set(area) | set(s for s, t in moved)
            self._lane_change(k, locks, slides, sorted(changed), key)

    # ---- Page follow ----
    def _page_follow_tick(self):
        if not _SHARED.step_follow or _SHARED.menu:
            return
        clip = self._step_clip()
        if clip is None or not _flag(clip, "is_playing"):
            return
        try:
            pos = clip.playing_position - self._step_origin(clip)
        except Exception:
            return
        page = int(math.floor(pos / self._step_len() + 1e-6)) // STEP_PAGE
        if 0 <= page < self._step_pages(clip) and page != _SHARED.step_page:
            _SHARED.step_page = page
            _SHARED.step_cache = None
