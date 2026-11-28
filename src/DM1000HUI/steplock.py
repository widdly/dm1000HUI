# Step editor, part 4: parameter locks. ROUTING [1]-[8] are 8 lock lanes, each one parameter of
# the clip's track (a device control, or the track's volume / pan / a send). Press a lane's
# button and the faders edit that parameter step by step (press again: velocity back on the
# faders); hold it 1 s to clear the lane; OPTION + press unlocks the page on that lane; press an
# empty button, then choose its parameter on the desk (any V-pot scrolls the list of devices;
# push enters one, ".." goes back, push on a parameter takes it). [ON] (released without turning
# a V-pot) clears a step; OPTION + fader moves every set step on the page together. [DIRECT]
# lists the lanes (and puts velocity back on the faders). Lanes belong to the track and are saved
# with the Set. On the desk these are "clip envelopes" (ENV 1-8), as Live calls them.
#
# A lane is stored as the clip's own automation envelope for that parameter: the base value
# everywhere, and each locked step a flat stretch with its own value (or a staircase towards the
# next step's value: a slide, OPTION + [ON]). An edit writes only the steps it changes
# (insert_step over the step), so automation drawn in Live elsewhere in the clip is kept.
import math
import time
from .settings import *
from .shared import _SHARED, _flag
from .stepdefs import *

LANES = 8
LANE_EPS = 1e-4             # a step whose value is within this (x the range) of the base is unlocked
LANE_BLINK_FAST = 2         # ticks: an empty lane waiting for its parameter
LANE_SLIDE = 4              # flat parts in a sliding lock's staircase
LANE_HAS_LIFE = 1.0         # s: how long "lane has set steps" (ROUTING LEDs, DIRECT) is cached


class StepLockMixin(object):
    # ---- the lanes of the clip's track ----
    def _lane_track(self):
        clip = self._step_clip()
        try:
            return clip.canonical_parent.canonical_parent if clip is not None else None
        except Exception:
            return None

    def _lanes(self):
        # The 8 lane parameters of the clip's track (a list kept in _SHARED.lanes).
        track = self._lane_track()
        if track is None:
            return [None] * LANES
        for entry in _SHARED.lanes:
            if entry[0] == track:
                return entry[1]
        lanes = [None] * LANES
        _SHARED.lanes.append([track, lanes])
        return lanes

    def _lane_param(self, k):
        if k is None:
            return None
        p = self._lanes()[k]
        try:
            p.value                             # still there?
            return p
        except Exception:
            return None

    def _lane_of_track(self, p):
        # Only this track's devices and mixer can be automated in its clips.
        owner = self._track_of(p)
        return owner is not None and owner == self._lane_track()

    # ---- reading / writing a lane (the clip's automation envelope) ----
    # A lock's value is read just after its step's grid line. A sliding lock is a staircase of
    # LANE_SLIDE flat parts inside its step, from its value towards the next step's value, so a
    # step whose value at its end differs from its start slides.
    def _lane_read(self, k):
        # {"base": value, "locks": {absolute step: value}, "slides": set of steps} for lane k in
        # the current clip, cached until the next write or ~50 ms.
        cache = _SHARED.lane_cache.get(k)
        now = time.time()
        if cache is not None and now - cache[0] < 0.05:
            return cache[1]
        p = self._lane_param(k)
        clip = self._step_clip()
        data = {"base": 0.0, "locks": {}, "slides": set()}
        if p is not None and clip is not None:
            data["base"] = p.value
            try:
                env = clip.automation_envelope(p)
            except Exception:
                env = None
            if env is not None:
                step = self._step_len()
                origin = self._step_origin(clip)
                vals = []
                for s in range(self._step_total(clip)):
                    try:
                        t = origin + s * step
                        vals.append((s, env.value_at_time(t + step * 0.01),
                                     env.value_at_time(t + step * 0.99)))
                    except Exception:
                        pass
                if vals:
                    eps = LANE_EPS * (p.max - p.min)
                    q = lambda v: round(v / eps) if eps else v
                    counts = {}
                    for s, v, e in vals:
                        counts[q(v)] = counts.get(q(v), 0) + 1
                    common = max(counts, key=lambda c: counts[c])
                    base = [v for s, v, e in vals if q(v) == common][0]
                    data["base"] = base
                    data["locks"] = dict((s, v) for s, v, e in vals if abs(v - base) > eps)
                    data["slides"] = set(s for s, v, e in vals
                                         if s in data["locks"] and abs(e - v) > eps)
        _SHARED.lane_cache[k] = (now, data)
        return data

    def _lane_change(self, k, locks, slides, steps, undo_key):
        # Write lane k after an edit: locks / slides are the lane's new state, steps the absolute
        # steps whose value changed. Only those steps (and a sliding step just before one, which
        # slides towards it) are written; the rest of the envelope is left as it is. The last
        # lock gone = the envelope is cleared, so the parameter is free again.
        p = self._lane_param(k)
        clip = self._step_clip()
        if p is None or clip is None:
            return False
        data = self._lane_read(k)
        base = data["base"]
        step = self._step_len()
        origin = self._step_origin(clip)
        total = self._step_total(clip)
        try:
            env = clip.automation_envelope(p)
        except Exception:
            env = None
        _SHARED.lane_has.pop(k, None)
        if env is None and not locks:
            return True
        self._undo_touch(undo_key)
        try:
            if not locks:
                clip.clear_envelope(p)
            else:
                if env is None:
                    env = clip.create_automation_envelope(p)
                    env.insert_step(origin, total * step, base)
                todo = set(s for s in steps if 0 <= s < total)
                todo |= set((s - 1) % total for s in todo if (s - 1) % total in slides)
                for s in sorted(todo):
                    self._lane_draw(env, s, locks, slides, base, origin, step, total)
        except Exception as e:
            self.log_message("DM1000HUI: envelope lane write failed: %s" % e)
            _SHARED.lane_cache.pop(k, None)
            return False
        _SHARED.lane_cache.pop(k, None)
        return True

    def _lane_draw(self, env, s, locks, slides, base, origin, step, total):
        v = locks.get(s, base)
        t = origin + s * step
        if s in locks and s in slides:
            to = locks.get((s + 1) % total, base)
            part = step / float(LANE_SLIDE)
            for i in range(LANE_SLIDE):
                env.insert_step(t + i * part, part, v + (to - v) * i / float(LANE_SLIDE))
        else:
            env.insert_step(t, step, v)

    def _lane_value(self, g):
        # Lane value on page step g: its lock, else the base.
        data = self._lane_read(_SHARED.lane_sel)
        return data["locks"].get(_SHARED.step_page * STEP_PAGE + g, data["base"])

    def _lane_locked(self, g):
        if _SHARED.lane_sel is None:
            return False
        return (_SHARED.step_page * STEP_PAGE + g) in self._lane_read(_SHARED.lane_sel)["locks"]

    def _lane_sliding(self, g):
        if _SHARED.lane_sel is None:
            return False
        return (_SHARED.step_page * STEP_PAGE + g) in self._lane_read(_SHARED.lane_sel)["slides"]

    def _lane_set(self, g, v):
        # A fader on the selected lane: lock step g to v (OPTION: move every lock on the page).
        k = _SHARED.lane_sel
        p = self._lane_param(k)
        if p is None or self._step(g) is None:
            return
        if _SHARED.option:
            self._lane_shift_page(k, p, g, v)
            return
        data = self._lane_read(k)
        s = _SHARED.step_page * STEP_PAGE + g
        locks = dict(data["locks"])
        locks[s] = max(p.min, min(p.max, v))
        if not self._lane_change(k, locks, set(data["slides"]), [s], ("lane", k, g)):
            return
        _SHARED.step_group = g // 4             # the 2x40 shows this fader's group of four
        _SHARED.overlay_until = 0.0

    def _lane_shift_page(self, k, p, g, v):
        # OPTION + fader g: every locked step on the page moves by as much as the fader moved.
        data = self._lane_read(k)
        first = _SHARED.step_page * STEP_PAGE
        page = [s for s in data["locks"] if first <= s < first + STEP_PAGE]
        now = time.time()
        rel = _SHARED.lane_rel
        if rel is not None and rel[0] == (k, g) and now - rel[2] < 1.0:
            prev = rel[1]                       # the fader's last position in this gesture
        else:
            prev = self._lane_value(g)
        _SHARED.lane_rel = ((k, g), v, now)
        if not page:
            self._joy_message("No envelope steps on this page", "OPTION + fader moves them all")
            return
        delta = v - prev
        locks = dict(data["locks"])
        for s in page:
            locks[s] = max(p.min, min(p.max, locks[s] + delta))
        if self._lane_change(k, locks, set(data["slides"]), page, ("lane all", k)):
            _SHARED.step_group = g // 4
            _SHARED.overlay_until = 0.0

    def _lane_slide(self, g):
        # OPTION + [ON] on a lock lane: the step's lock slides to the next step's value (again: flat).
        k = _SHARED.lane_sel
        data = self._lane_read(k)
        s = _SHARED.step_page * STEP_PAGE + g
        if s not in data["locks"]:
            self._joy_message("Set the step's value first", "then OPTION + [ON] makes it slide")
            return
        slides = set(data["slides"])
        slides.symmetric_difference_update([s])
        self._lane_change(k, dict(data["locks"]), slides, [s], ("slide", k, g))

    def _lane_unlock(self, g):
        k = _SHARED.lane_sel
        data = self._lane_read(k)
        s = _SHARED.step_page * STEP_PAGE + g
        if s in data["locks"]:
            locks = dict(data["locks"])
            del locks[s]
            self._lane_change(k, locks, set(data["slides"]) - set([s]), [s], ("unlock", k, g))

    def _lane_unlock_page(self, k):
        data = self._lane_read(k)
        first = _SHARED.step_page * STEP_PAGE
        page = [s for s in data["locks"] if first <= s < first + STEP_PAGE]
        if page:
            locks = dict((s, v) for s, v in data["locks"].items() if s not in page)
            self._lane_change(k, locks, set(data["slides"]) - set(page), page, ("unlock page", k))
            self._undo_close()
            self._joy_message("ENV %d: page cleared" % (k + 1), "Ctrl+Z in Live undoes it")

    def _lane_has_locks(self, k):
        # Lane k has set steps in this clip (read from the steps: an envelope can exist with
        # none set). Cached ~1 s for the ROUTING LEDs; any write clears the cache.
        if self._lane_param(k) is None or self._step_clip() is None:
            return False
        now = time.time()
        hit = _SHARED.lane_has.get(k)
        if hit is not None and now - hit[0] < LANE_HAS_LIFE:
            return hit[1]
        has = bool(self._lane_read(k)["locks"])
        _SHARED.lane_has[k] = (now, has)
        return has

    # ---- the ROUTING buttons ----
    def _lane_button(self, k, down):
        # ROUTING [k+1] in the step editor (from the joystick port's instance).
        now = time.time()
        if down:
            _SHARED.lane_down[k] = now
            return
        t0 = _SHARED.lane_down.pop(k, None)
        if t0 is None:
            return
        held = now - t0 >= SLOT_HOLD
        for inst in list(_SHARED.instances):
            if inst._unit == 0:                 # act where the display and undo live
                inst._lane_press(k, held)

    def _lane_press(self, k, held):
        if _SHARED.lane_assign == k:            # assigning: the same button again takes the
            cand = self._lane_pick_param()      # parameter highlighted in the list, or cancels
            _SHARED.lane_assign = None
            _SHARED.lane_pick = None
            if cand is not None:
                self._lane_assign_to(k, cand)
            return
        p = self._lane_param(k)
        if held:
            if p is not None:                   # hold: delete its envelope in this clip, unassign
                had = self._lane_delete(k, p)
                self._lanes()[k] = None
                if _SHARED.lane_sel == k:
                    _SHARED.lane_sel = None
                self._lane_refresh()
                self._joy_message(("ENV %d removed: %s" % (k + 1, self._lane_name(p)))[:40],
                                  "" if had else "(no envelope in this clip)")
            return
        if p is None:                           # an empty lane: choose its parameter on the desk
            if self._step_clip() is None:
                return
            _SHARED.lane_assign = k
            _SHARED.lane_pick = {"dev": None, "i": 0}
            try:                                # (or click a control in Live: _lane_poll_assign)
                _SHARED.lane_assign_from = self.song().view.selected_parameter
            except Exception:
                _SHARED.lane_assign_from = None
            return
        if _SHARED.option:                      # OPTION + ROUTING: unlock the page on this lane
            self._lane_unlock_page(k)
            return
        _SHARED.lane_sel = None if _SHARED.lane_sel == k else k
        self._lane_refresh()
        if _SHARED.lane_sel is not None:
            self._joy_message("ENV %d: %s" % (k + 1, self._lane_name(p)), "faders = this envelope")

    def _lane_delete(self, k, p):
        # Delete lane k's envelope in the current clip (one undo step). False = it had no set steps.
        clip = self._step_clip()
        if clip is None or not self._lane_read(k)["locks"]:
            return False
        self._undo_touch(("env delete", k))
        try:
            clip.clear_envelope(p)
        except Exception as e:
            self.log_message("DM1000HUI: envelope delete failed: %s" % e)
        self._undo_close()
        _SHARED.lane_cache.pop(k, None)
        _SHARED.lane_has.pop(k, None)
        return True

    def _lane_name(self, p):
        try:
            owner = p.canonical_parent
            dev = owner.name if hasattr(owner, "parameters") else "Mixer"
        except Exception:
            dev = ""
        return ("%s %s" % (dev, p.name)).strip()

    def _lane_poll_assign(self):
        # While a ROUTING key flashes: a control clicked (or moved) in Live is taken at once, if
        # it is on this track. Nothing is assigned at any other time.
        k = _SHARED.lane_assign
        if k is None:
            return
        try:
            p = self.song().view.selected_parameter
        except Exception:
            p = None
        if p is None or p == _SHARED.lane_assign_from:
            return
        _SHARED.lane_assign_from = p
        if not self._lane_of_track(p):
            self._joy_message("Not on this track", "click a control of this track")
            return
        self._lane_assign_to(k, p)

    def _lane_assign_to(self, k, p):
        self._lanes()[k] = p
        _SHARED.lane_assign = None
        _SHARED.lane_pick = None
        _SHARED.lane_sel = k
        _SHARED.lane_cache.pop(k, None)
        self._lane_refresh()
        self._joy_message("ENV %d: %s" % (k + 1, self._lane_name(p)), "faders = this envelope")
        self.log_message("DM1000HUI: envelope lane %d = %s" % (k + 1, self._lane_name(p)))

    def _lane_refresh(self):
        _SHARED.lane_cache = {}
        _SHARED.lane_has = {}
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._last_tx = [None] * NUM_STRIPS     # the faders show something else now
                inst._last_rx = [None] * NUM_STRIPS

    def _lane_route_leds(self):
        # ROUTING LEDs in the step editor: lit = lane on the faders, blinking = lane with locks
        # in this clip, fast blinking = waiting for a parameter. DIRECT lit while a lane is on.
        blink = (self._tick // SLOT_BLINK_TICKS) % 2 == 0
        fast = (self._tick // LANE_BLINK_FAST) % 2 == 0
        want = []
        for k in range(LANES):
            if _SHARED.lane_assign == k:
                want.append(fast)
            elif _SHARED.lane_sel == k and self._lane_param(k) is not None:
                want.append(True)
            else:
                want.append(blink if self._lane_has_locks(k) else False)
        want.append(_SHARED.lane_sel is not None)
        return want

    def _lane_lines(self):
        # The assign list, browser style: the device list, or a device's parameters with ".."
        # first to go back up.
        k = _SHARED.lane_assign
        names, title = self._lane_pick_list()
        if not names:
            return ("ENV %d: no devices on this track" % (k + 1), "ROUTING %d: cancel" % (k + 1))
        i = max(0, min(len(names) - 1, _SHARED.lane_pick["i"]))
        count = " %d/%d" % (i + 1, len(names))
        head = ("ENV %d: %s" % (k + 1, title if _SHARED.lane_pick["dev"] is not None
                                 else "choose, or click in Live"))[:40 - len(count)]
        prev = names[i - 1][:11] if i > 0 else ""
        nxt = names[i + 1][:11] if i + 1 < len(names) else ""
        cur = "[" + names[i][:14] + "]"
        return (head.ljust(40 - len(count)) + count,
                (prev.rjust(11) + " " + cur.center(16) + " " + nxt.ljust(11))[:40])

    # ---- choosing the parameter on the desk: V-pot 1 = device, V-pot 2 = its parameter ----
    def _lane_choices(self):
        # [(name, [parameters])]: the track's devices (top level), then its mixer. In the drum view
        # the focus pad's own devices come first ("Kick: Simpler"), so a lane can be one drum's.
        track = self._lane_track()
        out = []
        if track is None:
            return out
        pad = self._drum_focus_pad() if self._drum_on() else None
        if pad is not None:
            try:
                for d in list(pad.chains)[0].devices:
                    params = list(d.parameters)
                    if params:
                        out.append(("%s: %s" % (self._drum_name(pad, 8), d.name), params))
            except Exception:
                pass
        try:
            devices = list(track.devices)
        except Exception:
            devices = []
        for d in devices:
            try:
                params = list(d.parameters)
            except Exception:
                params = []
            if params:
                out.append((d.name, params))
        try:
            m = track.mixer_device
            out.append(("Mixer", [m.volume, m.panning] + list(m.sends)))
        except Exception:
            pass
        return out

    def _lane_pick_list(self):
        # (names, title) of the list shown: devices (with ">"), or one device's parameters.
        choices = self._lane_choices()
        dev = _SHARED.lane_pick["dev"] if _SHARED.lane_pick else None
        if dev is None or not 0 <= dev < len(choices):
            return [name + " >" for name, params in choices], "choose a device"
        name, params = choices[dev]
        return [".."] + [p.name for p in params], self._short(name, 16).strip() + " >"

    def _lane_pick_turn(self, clicks):
        # Any V-pot or knob while assigning: move through the list.
        if _SHARED.lane_pick is None:
            return
        names, title = self._lane_pick_list()
        _SHARED.lane_pick["i"] = max(0, min(len(names) - 1, _SHARED.lane_pick["i"] + clicks))

    def _lane_pick_param(self):
        # The parameter highlighted in the list, or None (a device or "..").
        pick = _SHARED.lane_pick
        if pick is None or pick["dev"] is None or pick["i"] < 1 or _SHARED.lane_assign is None:
            return None
        try:
            return self._lane_choices()[pick["dev"]][1][pick["i"] - 1]
        except Exception:
            return None

    def _lane_pick_push(self):
        # A V-pot push while assigning: into a device, ".." back to the devices, or take the
        # parameter.
        pick = _SHARED.lane_pick
        if pick is None:
            return
        if pick["dev"] is None:
            if self._lane_choices():
                _SHARED.lane_pick = {"dev": pick["i"], "i": 1}
            return
        if pick["i"] == 0:
            _SHARED.lane_pick = {"dev": None, "i": pick["dev"]}
            return
        p = self._lane_pick_param()
        if p is not None:
            self._lane_assign_to(_SHARED.lane_assign, p)

    # ---- [DIRECT]: the list of lanes ----
    def _lane_direct(self):
        if _SHARED.lane_sel is not None:
            _SHARED.lane_sel = None             # velocity back on the faders
            self._lane_refresh()
        cells = []
        for k in range(LANES):
            p = self._lane_param(k)
            name = self._short(p.name, 6) if p is not None else "-"
            mark = "*" if p is not None and self._lane_has_locks(k) else ""
            cells.append(("%d %s%s" % (k + 1, name, mark)).ljust(10)[:10])
        self._joy_message("".join(cells[:4]), "".join(cells[4:]))
        _SHARED.overlay_until = time.time() + 4.0

    def _lane_meter_frac(self, g):
        p = self._lane_param(_SHARED.lane_sel)
        if p is None or p.max == p.min:
            return 0.0
        return (self._lane_value(g) - p.min) / (p.max - p.min)

    # ---- saved with the Set: lanes per track ----
    def _lane_ref(self, p):
        try:
            owner = p.canonical_parent
            if hasattr(owner, "parameters"):
                return self._param_ref(p)
            track = owner.canonical_parent       # a mixer parameter
            tr = self._track_ref(track)
            if p == owner.volume:
                return {"mx": tr, "k": "volume"}
            if p == owner.panning:
                return {"mx": tr, "k": "panning"}
            return {"mx": tr, "k": "send", "i": list(owner.sends).index(p)}
        except Exception:
            return None

    def _lane_find(self, ref):
        if not ref:
            return None
        if "mx" not in ref:
            return self._find_param(ref)
        try:
            song = self.song()
            kind, i = ref["mx"]
            track = song.tracks[i] if kind == "t" else song.return_tracks[i] if kind == "r" else song.master_track
            mixer = track.mixer_device
            if ref["k"] == "send":
                return list(mixer.sends)[ref["i"]]
            return getattr(mixer, ref["k"])
        except Exception:
            return None

    def _lanes_snapshot(self):
        out = []
        for track, lanes in _SHARED.lanes:
            tr = self._track_ref(track)
            refs = [self._lane_ref(p) if p is not None else None for p in lanes]
            if tr is not None and any(refs):
                out.append([tr, refs])
        return out

    def _lanes_load(self, data):
        _SHARED.lanes = []
        song = self.song()
        for tr, refs in data or []:
            try:
                kind, i = tr
                track = song.tracks[i] if kind == "t" else song.return_tracks[i] if kind == "r" else song.master_track
            except Exception:
                continue
            lanes = [self._lane_find(r) for r in refs][:LANES]
            _SHARED.lanes.append([track, lanes + [None] * (LANES - len(lanes))])
