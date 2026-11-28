# Step editor, part 1: the clip's notes. Reading a page of steps (each step a small description:
# pitches, start, length, velocity, roll), writing a step back, the per-layer edits, chords,
# key / scale (guess, snap, name tag) and undo grouping. See stepedit.py for the overview.
import math
import time
import Live
from .settings import *
from .liveapi import notes_get, notes_remove, notes_add, notes_all, notes_replace_all
from .shared import _SHARED, _flag
from .clipparam import _get_notes, _put_notes
from .stepdefs import *
from .stepdefs import _len_text


class StepNotesMixin(object):
    # ---- undo: one Live undo step per gesture (also used by clip mode's note tools) ----
    def _undo_touch(self, key):
        now = time.time()
        open_ = _SHARED.undo_open
        if open_ is not None and open_[0] == key:
            _SHARED.undo_open = (key, now)
            return
        self._undo_close()
        try:
            self.song().begin_undo_step()
            _SHARED.undo_open = (key, now)
        except Exception:
            _SHARED.undo_open = None

    def _undo_close(self):
        if _SHARED.undo_open is None:
            return
        _SHARED.undo_open = None
        try:
            self.song().end_undo_step()
        except Exception:
            pass

    def _undo_tick(self):
        open_ = _SHARED.undo_open
        if open_ is not None and time.time() - open_[1] > UNDO_QUIET:
            self._undo_close()

    # ---- the clip, its grid and the page ----
    def _step_slot(self):
        # The Session slot the editor is on (the selected track's highlighted slot), or None.
        try:
            song = self.song()
            slot = song.view.highlighted_clip_slot
            if slot is not None and slot in list(song.view.selected_track.clip_slots):
                return slot
        except Exception:
            pass
        return None

    def _step_clip(self):
        # The clip being edited (MIDI, or audio for the audio view): the one in the selected slot
        # (an empty slot: none), else the one in Live's Clip View.
        slot = self._step_slot()
        if slot is not None:
            try:
                clip = slot.clip if slot.has_clip else None
            except Exception:
                clip = None
        else:
            clip = self._detail_clip()
        if clip is None or not (_flag(clip, "is_midi_clip") or _flag(clip, "is_audio_clip")):
            return None
        return clip

    def _step_len(self):
        return STEP_GRIDS[_SHARED.step_grid][3]

    def _step_origin(self, clip):
        try:
            return float(clip.loop_start if clip.looping else clip.start_marker)
        except Exception:
            return 0.0

    def _step_span(self, clip):
        try:
            return float((clip.loop_end - clip.loop_start) if clip.looping
                         else (clip.end_marker - clip.start_marker))
        except Exception:
            return 4.0

    def _step_total(self, clip):
        return max(1, int(math.ceil(self._step_span(clip) / self._step_len() - 1e-6)))

    def _step_pages(self, clip):
        return max(1, (self._step_total(clip) + STEP_PAGE - 1) // STEP_PAGE)

    def _grid_from_clip(self, clip):
        try:
            q = clip.view.grid_quantization
            trip = bool(clip.view.grid_is_triplet)
            names = Live.Clip.GridQuantization
            for i, (label, name, t, beats) in enumerate(STEP_GRIDS):
                if q == getattr(names, name) and t == trip:
                    return i
        except Exception:
            pass
        return GRID_16

    def _grid_to_clip(self, clip):
        label, name, trip, beats = STEP_GRIDS[_SHARED.step_grid]
        try:
            clip.view.grid_quantization = getattr(Live.Clip.GridQuantization, name)
            clip.view.grid_is_triplet = trip
        except Exception:
            pass

    # ---- reading: the page's steps from the clip's notes ----
    # Notes starting together form an event. A roll is a chain of events with the same pitches,
    # evenly spaced at one of the ROLL_RATES, each lasting one spacing (the last may be shorter);
    # it belongs to the step where it starts, and the steps it runs over are "covered".
    def _step_page_data(self, pitch=-1):
        # [16 step descriptions] for the current page, cached until the next write or ~50 ms.
        # pitch: only that note (the drum view's rows); -1 = the editor's own (the focus pad's
        # note in the drum view, else every note).
        if pitch == -1:
            pitch = self._drum_focus_pitch()
        cache = _SHARED.step_cache or {}
        now = time.time()
        hit = cache.get(pitch)
        if hit is not None and now - hit[0] < 0.05:
            return hit[1]
        clip = self._step_clip()
        data = [None] * STEP_PAGE
        if clip is not None:
            data = self._step_read(clip, pitch)
        cache[pitch] = (now, data)
        _SHARED.step_cache = cache
        return data

    def _step_read(self, clip, pitch=None):
        step = self._step_len()
        origin = self._step_origin(clip)
        first = _SHARED.step_page * STEP_PAGE
        total = self._step_total(clip)
        end = origin + self._step_span(clip)
        lo = origin + (first - STEP_PAGE - WIN_BEFORE) * step      # the page before (rolls that
        try:                                                        # reach in) and after (glides)
            notes = [] if _flag(clip, "is_audio_clip") else notes_get(
                clip, lo, 3 * STEP_PAGE * step, 0 if pitch is None else pitch, 128 if pitch is None else 1)
        except Exception:
            notes = []
        evs = []                                # [{t, notes, pitches, dur, vel}] by start time
        for n in sorted(notes, key=lambda n: (n[1], n[0])):
            if evs and abs(evs[-1]["t"] - n[1]) < 1e-5:
                evs[-1]["notes"].append(n)
            else:
                evs.append({"t": n[1], "notes": [n]})
        for e in evs:
            e["pitches"] = sorted(set(n[0] for n in e["notes"]))
            e["dur"] = max(n[2] for n in e["notes"])
            e["vel"] = max(n[3] for n in e["notes"])
            e["chance"] = min(n[5] if len(n) > 5 else 1.0 for n in e["notes"])
        chains = {}                             # head event index -> [event indices]
        claimed = set()
        for i in range(len(evs)):
            if i not in claimed:
                chain = self._roll_chain(evs, i, step)
                if chain:
                    chains[i] = chain
                    claimed.update(chain[1:])

        def step_of(t):
            return int(math.floor((t - origin) / step + WIN_BEFORE))
        groups = {}
        for i, e in enumerate(evs):
            if i not in claimed:
                groups.setdefault(step_of(e["t"]), []).append(i)
        heads = [e["t"] for i, e in enumerate(evs) if i not in claimed]
        reps = {}
        for k in sorted(groups):
            t0 = origin + k * step
            later = [t for t in heads if t >= t0 + WIN_AFTER * step - 1e-6]
            reps[k] = self._step_parse(evs, groups[k], chains, t0, k, later[0] if later else end)
        covered = {}
        for head, chain in chains.items():
            k0 = step_of(evs[head]["t"])
            for j in chain[1:]:
                kj = step_of(evs[j]["t"])
                if kj != k0 and kj not in groups and k0 in reps:
                    covered[kj] = reps[k0]
        data = [None] * STEP_PAGE
        for g in range(STEP_PAGE):
            k = first + g
            if k >= total:
                continue
            if k in reps:
                data[g] = reps[k]
            else:
                data[g] = self._step_empty(origin + k * step, k, covered.get(k))
        return data

    def _roll_chain(self, evs, i, step):
        # The events of a roll starting at event i, or None.
        e = evs[i]
        for rate in ROLL_RATES:
            s = rate * step
            if abs(e["dur"] - s) > 0.02 * s:
                continue
            chain = [i]
            cur = i
            while True:
                want = evs[cur]["t"] + s
                nxt = None
                for j in range(cur + 1, len(evs)):
                    if evs[j]["t"] > want + 1e-3:
                        break
                    if abs(evs[j]["t"] - want) <= 1e-3 and evs[j]["pitches"] == e["pitches"]:
                        nxt = j
                        break
                if nxt is None or abs(evs[cur]["dur"] - s) > 0.02 * s:
                    break
                chain.append(nxt)
                cur = nxt
                if evs[nxt]["dur"] < s - 0.02 * s:
                    break                       # a shortened last hit ends the roll
            if len(chain) >= 2:
                return chain
        return None

    def _step_empty(self, t0, k, covered=None):
        return {"t0": t0, "abs": k, "on": False, "notes": [], "pitches": [], "root": None,
                "start": t0, "dur": LENGTHS[_SHARED.step_deflen] * self._step_len(), "vel": 0,
                "rate": 0.0, "shape": "", "chord": "", "loose": False, "next": t0,
                "covered": covered, "chance": 1.0}

    def _step_parse(self, evs, idxs, chains, t0, k, next_start):
        step = self._step_len()
        st = self._step_empty(t0, k)
        st["on"] = True
        st["next"] = next_start
        head = idxs[0]
        e = evs[head]
        st["pitches"] = list(e["pitches"])
        st["root"] = e["pitches"][0]
        st["start"] = e["t"]
        st["dur"] = e["dur"]
        st["vel"] = e["vel"]
        st["chance"] = e["chance"]
        owned = list(idxs)
        if head in chains:
            chain = chains[head]
            last = evs[chain[-1]]
            s = evs[chain[1]]["t"] - e["t"]
            st["rate"] = min(ROLL_RATES, key=lambda r: abs(r * step - s))
            st["dur"] = last["t"] + last["dur"] - e["t"]
            vels = [evs[j]["vel"] for j in chain]
            st["vel"] = max(vels)
            st["shape"] = ("up" if all(vels[i] < vels[i + 1] for i in range(len(vels) - 1)) else
                           "dn" if all(vels[i] > vels[i + 1] for i in range(len(vels) - 1)) else "")
            owned += chain[1:]
        st["loose"] = len(idxs) > 1
        st["notes"] = [n for j in owned for n in evs[j]["notes"]]
        for j in idxs[1:]:                      # (a loose step's later notes: replaced when edited)
            if j in chains:
                st["notes"] += [n for c in chains[j][1:] for n in evs[c]["notes"]]
        if len(st["pitches"]) > 1:
            st["chord"] = self._chord_name([p - st["root"] for p in st["pitches"][1:]]) or "poly"
        return st

    def _step(self, g):
        if not 0 <= g < STEP_PAGE:
            return None
        return self._step_page_data()[g]

    def _page_low(self):
        roots = [st["root"] for st in self._step_page_data() if st and st["on"]]
        return min(roots) if roots else 48

    # ---- writing a step ----
    def _step_build(self, st):
        # The notes a step description stands for (mute flags are never written; every note gets
        # the step's Chance).
        out = []
        rate = st["rate"]
        n = 1
        s = st["dur"]
        if rate:
            s = rate * self._step_len()
            n = max(1, int(math.ceil(st["dur"] / s - 1e-6)))
        for i in range(n):
            t = st["start"] + i * s
            d = min(s, st["start"] + st["dur"] - t)
            v = st["vel"]
            if n > 1 and st["shape"] == "up":
                v = st["vel"] * (0.5 + 0.5 * i / (n - 1))
            elif n > 1 and st["shape"] == "dn":
                v = st["vel"] * (1.0 - 0.5 * i / (n - 1))
            for p in st["pitches"]:
                out.append((int(p), float(t), float(max(0.001, d)), int(max(1, min(127, round(v)))), False,
                            float(st.get("chance", 1.0))))
        return out

    def _step_replace(self, cur, new, undo_key):
        # Remove exactly the notes step cur was read from, then write what new describes.
        clip = self._step_clip()
        if clip is None or cur is None:
            return
        self._undo_touch(undo_key)
        try:
            for n in cur["notes"]:
                notes_remove(clip, n[1] - 1e-5, 2e-5, int(n[0]), 1)
            if new is not None and new["on"] and new["pitches"]:
                notes_add(clip, self._step_build(new))
        except Exception as e:
            self.log_message("DM1000HUI: step write failed: %s" % e)
        _SHARED.step_cache = None

    def _step_write(self, g, new, undo_key):
        self._step_replace(self._step(g), new, undo_key)

    def _step_get(self, g):
        # Step g's description to edit: a copy, switched on. An empty step comes back as it was
        # earlier in this session, else as one note at the last pitch used; a step covered by a
        # roll first cuts that roll short where the step starts.
        st = self._step(g)
        if st is None:
            return None
        if st["covered"] is not None:
            owner = st["covered"]
            cut = dict(owner)
            cut["pitches"] = list(owner["pitches"])
            cut["dur"] = max(0.001, st["t0"] - owner["start"])
            self._step_replace(owner, cut, ("cut", st["abs"]))
            st = self._step(g)
        new = dict(st)
        new["pitches"] = list(st["pitches"])
        new["loose"] = False
        if not st["on"]:
            mem = _SHARED.step_mem.get(self._mem_key(st["abs"]))
            if mem:
                new.update(dict(mem))
                new["pitches"] = list(mem["pitches"])
                new["start"] = st["t0"] + (mem["start"] - mem["t0"])
                new["t0"] = st["t0"]
                new["notes"] = st["notes"]
            else:
                pitch = self._drum_focus_pitch()        # (the drum view: the focus pad)
                new.update({"pitches": [_SHARED.step_last_pitch if pitch is None else pitch], "start": st["t0"],
                            "dur": LENGTHS[_SHARED.step_deflen] * self._step_len(),
                            "vel": _SHARED.step_defvel + 1, "rate": 0.0, "shape": "", "chance": 1.0})
            new["on"] = True
        new["root"] = new["pitches"][0]
        return new

    def _mem_key(self, k):
        # Remembered (switched-off) steps: per step, and per pad in the drum view.
        pitch = self._drum_focus_pitch()
        return k if pitch is None else (pitch, k)

    def _step_gate(self, g):
        st = self._step(g)
        if st is None:
            return
        if st["on"]:
            mem = dict(st)
            mem["notes"] = []
            _SHARED.step_mem[self._mem_key(st["abs"])] = mem
            self._step_write(g, None, ("gate", g))
        else:
            self._step_write(g, self._step_get(g), ("gate", g))

    def _step_set_velocity(self, g, v):
        _SHARED.step_group = g // 4
        st = self._step_get(g)                  # moving the fader of an empty step switches it on
        if st is None:
            return
        st["vel"] = max(1, min(127, int(round(v))))
        self._step_write(g, st, ("vel", g))

    def _roll_hits(self, st):
        # How many hits a rolled step has (its length / the roll's spacing).
        return int(math.ceil(st["dur"] / (st["rate"] * self._step_len()) - 1e-6)) if st["rate"] else 0

    def _is_glide(self, st):
        return bool(st and st["on"] and not st["rate"] and st["next"] > st["start"] and
                    st["dur"] >= st["next"] - st["start"] - 1e-3)

    def _step_glide(self, g):
        # OPTION + [ON]: glide = the note lasts up to the next note (legato); again: default length.
        st = self._step(g)
        if st is None or not st["on"]:
            return
        new = self._step_get(g)
        if self._is_glide(st):
            new["dur"] = LENGTHS[_SHARED.step_deflen] * self._step_len()
        else:
            new["dur"] = st["next"] - st["start"]
            new["rate"] = 0.0
        self._step_write(g, new, ("glide", g))

    # ---- the layers: one edit per step, also used by OPTION + V-pot for the whole page ----
    def _scale_pcs(self):
        root = _SHARED.step_key
        return set((root + i) % 12 for i in STEP_SCALES[_SHARED.step_scale][1])

    def _edit_pitch(self, st, clicks, fresh):
        if fresh:
            return                              # an empty step: first switched on as it was
        root = st["pitches"][0]
        new = root
        locked = self._diatonic() and not _SHARED.alt
        pcs = self._scale_pcs()
        for _ in range(abs(clicks)):
            new += 1 if clicks > 0 else -1
            while locked and 0 <= new <= 127 and new % 12 not in pcs:
                new += 1 if clicks > 0 else -1
        shift = max(-min(st["pitches"]), min(127 - max(st["pitches"]), new - root))
        st["pitches"] = [p + shift for p in st["pitches"]]
        _SHARED.step_last_pitch = st["pitches"][0]

    def _edit_length(self, st, clicks):
        step = self._step_len()
        cur = st["dur"] / step
        if _SHARED.alt:                         # fine: 1/16 of a step
            new = max(1.0 / 16, cur + clicks / 16.0)
        else:
            i = min(range(len(LENGTHS)), key=lambda j: abs(LENGTHS[j] - cur))
            if abs(LENGTHS[i] - cur) > 1e-3 and (LENGTHS[i] > cur) == (clicks > 0):
                i -= 1 if clicks > 0 else -1    # between two values: the first click lands on one
            new = LENGTHS[max(0, min(len(LENGTHS) - 1, i + clicks))]
        st["dur"] = new * step                  # (a roll keeps its rate: more or fewer hits)

    def _edit_roll(self, st, clicks):
        cur = (st["rate"], st["shape"] if st["rate"] else "")
        i = ROLLS.index(cur) if cur in ROLLS else 0
        st["rate"], st["shape"] = ROLLS[max(0, min(len(ROLLS) - 1, i + clicks))]

    def _edit_delay(self, st, clicks):
        step = self._step_len()
        delay = (st["start"] - st["t0"]) / step + clicks * (0.01 if _SHARED.alt else DELAY_STEP)
        delay = max(-WIN_BEFORE + 0.01, min(MAX_DELAY, delay))
        st["start"] = st["t0"] + round(delay, 3) * step

    def _edit_velocity(self, st, clicks):
        st["vel"] = max(1, min(127, st["vel"] + clicks * (1 if _SHARED.alt else 2)))

    def _edit_chance(self, st, clicks):
        # Live's note probability: 5 % a click (ALT 1 %), 0-100 %.
        c = st.get("chance", 1.0) + clicks * (0.01 if _SHARED.alt else CHANCE_STEP)
        st["chance"] = max(0.0, min(1.0, round(c, 2)))

    def _step_edit(self, g, layer, clicks, undo_key):
        cur = self._step(g)
        if cur is None:
            return
        fresh = not cur["on"]
        st = self._step_get(g)                  # turning an empty step switches it on
        if layer == L_NOTE:
            self._edit_pitch(st, clicks, fresh)
        elif not fresh or layer not in (L_VEL, L_CHANCE):
            (self._edit_length if layer == L_LEN else self._edit_roll if layer == L_ROLL else
             self._edit_delay if layer == L_DELAY else self._edit_chance if layer == L_CHANCE else
             self._edit_velocity)(st, clicks)
        self._step_write(g, st, undo_key)

    # ---- chords ----
    def _chord_name(self, ivs):
        # Name of a chord from its semitones above the root ('' for none / unknown).
        ivs = tuple(sorted(set(ivs)))
        for name, chord in STEP_CHORDS:
            if chord and tuple(sorted(chord)) == ivs:
                return name
        return ""

    def _diatonic(self):
        return _SHARED.step_lock and _SHARED.step_scale != CHROMATIC

    def _chord_options(self, root):
        # [(menu name, [semitones above the root])] for this root: the fixed list, or with scale
        # lock on the chords built from the scale (names show the quality: "7th m7").
        if not self._diatonic():
            return [(name, list(ivs)) for name, ivs in STEP_CHORDS]
        key = _SHARED.step_key
        degrees = STEP_SCALES[_SHARED.step_scale][1]
        n = len(degrees)
        pc = (root - key) % 12
        base = min(range(n), key=lambda i: (pc - degrees[i]) % 12)     # nearest degree at or below

        def pitch(k):
            octave, d = divmod(base + k, n)
            return degrees[d] + 12 * octave - degrees[base]
        out = []
        for name, steps in STEP_DIATONIC:
            ivs = [pitch(k) for k in steps]
            quality = self._chord_name(ivs)
            out.append((name + ((" " + quality) if quality and name else ""), ivs))
        return out

    def _chord_index(self, st, options):
        if not st or not st["on"]:
            return 0
        ivs = sorted(set(p - st["pitches"][0] for p in st["pitches"][1:]))
        for i, (name, chord) in enumerate(options):
            if sorted(set(chord)) == ivs:
                return i
        return 0

    def _step_chord_turn(self, g, clicks):
        cur = self._step(g)
        st = self._step_get(g)
        if st is None:
            return
        options = self._chord_options(st["pitches"][0])
        i = max(0, min(len(options) - 1, self._chord_index(cur, options) + (1 if clicks > 0 else -1)))
        _SHARED.step_chord_view = g
        root = st["pitches"][0]
        st["pitches"] = [root] + [root + iv for iv in options[i][1] if root + iv <= 127]
        self._step_write(g, st, ("chord", g))

    def _step_single(self, g):
        st = self._step(g)
        if st is not None and st["on"] and len(st["pitches"]) > 1:
            new = self._step_get(g)
            new["pitches"] = new["pitches"][:1]
            self._step_write(g, new, ("chord", g))

    # ---- key and scale: guessed on opening a clip, snapped with scale lock, stored in the clip's name ----
    def _step_guess_scale(self, clip):
        try:
            notes = notes_get(clip, -10000.0, 1e6)
        except Exception:
            notes = []
        if not notes:
            return 0, CHROMATIC
        pcs = set(n[0] % 12 for n in notes)
        fits = []
        for si, (name, ivs) in enumerate(STEP_SCALES[:GUESS_SCALES]):
            for root in range(12):
                if pcs <= set((root + i) % 12 for i in ivs):
                    fits.append((len(ivs), si, root))
        if not fits:
            return 0, CHROMATIC
        size = min(f[0] for f in fits)
        fits = [f for f in fits if f[0] == size]
        last = max(notes, key=lambda n: (n[1], -n[0]))[0] % 12
        counts = {}
        for n in notes:
            counts[n[0] % 12] = counts.get(n[0] % 12, 0) + 1
        common = max(sorted(counts), key=lambda pc: counts[pc])
        for want in (last, common):
            for f in fits:
                if f[2] == want:
                    return f[2], f[1]
        return fits[0][2], fits[0][1]

    def _live_scale(self):
        # Live 12's song key and scale: ((key, scale index), Live's scale name); (None, name) when
        # the scale isn't in the editor's list, (None, "") without the API.
        song = self.song()
        try:
            root = int(song.root_note) % 12
            ivs = tuple(sorted(set(int(i) % 12 for i in song.scale_intervals)))
            name = str(song.scale_name)
        except Exception:
            return None, ""
        for i, (n, s) in enumerate(STEP_SCALES):
            if tuple(s) == ivs:
                return (root, i), name
        return None, name

    def _step_key_from_live(self):
        # [F1] NOTES, SELECT under Key or Scale: take Live's key and scale (stored on closing).
        found, name = self._live_scale()
        if found is None:
            self._joy_message(("Live's scale %s: not in the list" % name)[:40] if name
                              else "Live's scale isn't available", "key and scale unchanged")
            return
        _SHARED.step_key, _SHARED.step_scale = found
        _SHARED.step_settings_dirty = True
        self._joy_message("Key from Live: %s %s" % (NOTE_NAMES[found[0]], STEP_SCALES[found[1]][0]),
                          "stored in the clip when [F1] closes")

    def _snap_pitch(self, p):
        # Scale lock: an out-of-scale note is read as an altered degree and moves to that degree
        # of the scale (C minor: C# = b2 -> D, E = 3 -> Eb, F# = b5 -> G). A degree the scale
        # lacks (pentatonics): the nearest scale note, a tie going down.
        key = _SHARED.step_key
        ivs = STEP_SCALES[_SHARED.step_scale][1]
        degrees = SCALE_DEGREES[_SHARED.step_scale]
        iv = (p - key) % 12
        if iv in ivs:
            return p
        want = INTERVAL_DEGREE[iv]
        if want in degrees:
            target = ivs[degrees.index(want)]
            up = (target - iv) % 12
            new = p + up if up <= 6 else p - (12 - up)
            if 0 <= new <= 127:
                return new
        pcs = self._scale_pcs()
        for d in range(1, 7):
            if (p - d) % 12 in pcs and p - d >= 0:
                return p - d
            if (p + d) % 12 in pcs and p + d <= 127:
                return p + d
        return p

    def _step_snap(self, clip):
        # Scale lock: every note outside the scale moves onto it (_snap_pitch); notes that land
        # on the same pitch at the same time become one. One undo step.
        if clip is None:
            return
        notes = _get_notes(clip)
        moved = 0
        out = {}
        for n in notes:
            p = self._snap_pitch(n[0])
            if p != n[0]:
                moved += 1
            key = (p, round(n[1], 5))
            if key not in out or n[3] > out[key][3]:
                out[key] = [p] + list(n[1:])
        name = "%s %s" % (NOTE_NAMES[_SHARED.step_key], STEP_SCALES[_SHARED.step_scale][0])
        if not moved:
            self._joy_message("Scale lock: %s" % name, "every note already fits")
            return
        self._undo_touch(("snap",))
        try:
            _put_notes(clip, list(out.values()))
        except Exception as e:
            self.log_message("DM1000HUI: scale snap failed: %s" % e)
        self._undo_close()
        _SHARED.step_cache = None
        self._joy_message("Snapped %d note%s to %s" % (moved, "" if moved == 1 else "s", name),
                          "Ctrl+Z in Live undoes it")

    # The clip-name tag: see NAME_TAG (stepdefs.py).
    def _tag_read(self, clip):
        m = NAME_TAG.search(getattr(clip, "name", "") or "")
        if m is None:
            return None
        key, scale, grid, lock, length, drum, vel = m.groups()
        try:
            out = {"key": NOTE_NAMES.index(key),
                   "scale": [x[0] for x in STEP_SCALES].index(scale),
                   "grid": [x[0] for x in STEP_GRIDS].index(grid),
                   "lock": lock == "L",
                   "deflen": [_len_text(x) for x in LENGTHS].index(length),
                   "drum_off": drum == "N",
                   "defvel": max(1, min(127, int(vel))) - 1 if vel else STEP_DEFAULT_VEL - 1}
        except ValueError:
            return None
        return out

    def _tag_write(self, clip):
        if clip is None:
            return
        tag = " [%s|%s|%s|%s|%s]" % (NOTE_NAMES[_SHARED.step_key], STEP_SCALES[_SHARED.step_scale][0],
                                     STEP_GRIDS[_SHARED.step_grid][0], "L" if _SHARED.step_lock else "",
                                     _len_text(LENGTHS[_SHARED.step_deflen]) +
                                     ("|N" if _SHARED.drum_off else "") +
                                     ("|V%d" % (_SHARED.step_defvel + 1)
                                      if _SHARED.step_defvel + 1 != STEP_DEFAULT_VEL else ""))
        base = NAME_TAG.sub("", getattr(clip, "name", "") or "")
        if base + tag == clip.name:
            return
        self._undo_touch(("name",))
        try:
            clip.name = base + tag
        except Exception as e:
            self.log_message("DM1000HUI: storing settings in the clip name failed: %s" % e)
        self._undo_close()

    def _clip_title(self, clip):
        return NAME_TAG.sub("", getattr(clip, "name", "") or "") or "MIDI clip"
