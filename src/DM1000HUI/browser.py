# Live's browser on the desk: hot-swap (ASSIGN / COMPARE), insert, and clip loading.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class BrowserMixin(object):
    # Like Push: Live's browser tree, one list at a time on the 2x40. V-pot turn = scroll,
    # V-pot push (or Tab right) = open / load, Tab left = up a level.
    def _browser(self):
        return Live.Application.get_application().browser

    def _browse_roots(self, kind, dev, track):
        b = self._browser()
        def cat(name, attr):
            try:
                item = getattr(b, attr)
                return (name, "folder", item) if item is not None else None
            except Exception:
                return None
        dtype = None
        try:
            dtype = dev.type if dev is not None else None
        except Exception:
            pass
        T = getattr(getattr(Live, "Device", None), "DeviceType", None)
        if kind == "clip" and _flag(track, "has_midi_input"):
            return [e for e in [cat("Clips", "clips")] if e is not None]   # a sample would make a Simpler
        if kind == "clip":
            first = [cat("Samples", "samples"), cat("Clips", "clips")]
        elif kind == "swap" and T is not None and dtype == T.instrument:
            first = [cat("Sounds", "sounds"), cat("Drums", "drums"), cat("Instruments", "instruments")]
        elif kind == "swap" and T is not None and dtype == T.midi_effect:
            first = [cat("MIDI Effects", "midi_effects")]
        elif kind == "swap":
            first = [cat("Audio Effects", "audio_effects")]
        elif _flag(track, "has_midi_input"):
            first = [cat("Instruments", "instruments"), cat("MIDI Effects", "midi_effects"),
                     cat("Audio Effects", "audio_effects"), cat("Sounds", "sounds"), cat("Drums", "drums")]
        else:
            first = [cat("Audio Effects", "audio_effects")]
        rest = ([] if kind == "clip" else [cat("Max for Live", "max_for_live"), cat("Plug-ins", "plugins")]) + [
                cat("Packs", "packs"),
                cat("User Library", "user_library"), cat("Current Project", "current_project")]
        try:
            rest += [(f.name, "folder", f) for f in b.user_folders]
        except Exception:
            pass
        try:
            colors = [(c.name, "folder", c) for c in b.colors]
            if colors:
                rest.append(("Collections", "list", colors))
        except Exception:
            pass
        return [e for e in first + rest if e is not None]

    def _browse_entries(self, item):
        # The entries inside a browser item. A device that also holds presets opens to a list
        # whose first entry loads the device itself (Push does the same).
        kind, obj = item[1], item[2]
        if kind == "list":
            return list(obj)
        if kind == "plugin":
            try:
                return [((p or "<Empty %d>" % (i + 1)), "preset", i) for i, p in enumerate(obj.presets)]
            except Exception:
                return []
        out = []
        if kind == "device":
            out.append((obj.name, "load", obj))
        try:
            children = list(obj.children)
        except Exception:
            children = []
        plugin = None
        br = _SHARED.browse
        if br and br["kind"] == "swap" and type(br["dev"]).__name__ == "PluginDevice":
            plugin = br["dev"]
        for c in children:
            try:
                if plugin is not None and self._browser().relation_to_hotswap_target(c) == \
                        Live.Browser.Relation.equal:
                    out.append((c.name, "plugin", plugin))       # the plug-in itself: its presets
                elif getattr(c, "is_device", False):
                    out.append((c.name, "device", c))
                elif getattr(c, "is_folder", False) or not getattr(c, "is_loadable", False):
                    out.append((c.name, "folder", c))
                else:
                    out.append((c.name, "load", c))
            except Exception:
                pass
        return out

    def _browse_start(self, kind, key=None, slot=None):
        dev = _SHARED.dev
        song = self.song()
        track = song.view.selected_track
        if kind == "clip":                      # samples / clips into a Session slot
            try:
                b = self._browser()
                app = Live.Application.get_application()
                b.hotswap_target = None
                try:
                    # audio tracks: Live's samples filter (as Push). MIDI tracks: no filter, or
                    # the samples filter hides the MIDI clips in the Clips category.
                    b.filter_type = (Live.Browser.FilterType.disabled if _flag(track, "has_midi_input")
                                     else Live.Browser.FilterType.samples)
                except Exception:
                    pass
                app.view.show_view("Browser")
                app.view.show_view("Detail/Clip")
            except Exception as e:
                self.log_message("DM1000HUI: browse failed: %s" % e)
                return
            _SHARED.browse = {"kind": "clip", "dev": None, "track": track, "slot": None, "clipslot": slot,
                              "stack": [["", self._browse_roots("clip", None, track), 0]],
                              "find": False, "reload": False, "key": key,
                              "autoload": key == "compare", "auto": None, "loaded": None, "exit": False}
            if key in ("compare", "assign"):
                try:
                    self._browse_find_clip()
                except Exception as e:
                    self.log_message("DM1000HUI: could not find the clip's sample: %s" % e)
            try:
                roots = _SHARED.browse["stack"][0][1]
                self.log_message("DM1000HUI: browse samples (%s): %s" % (key, ", ".join(
                    "%s %d" % (r[0], len(self._browse_entries(r))) for r in roots[:4])))
            except Exception:
                self.log_message("DM1000HUI: browse samples (%s)" % key)
            self._browse_refresh()
            return
        if kind == "swap" and dev is None:
            kind = "insert"                     # no device to replace: add one, as INSERT does
        try:
            b = self._browser()
            app = Live.Application.get_application()
            if dev is not None:
                song.view.select_device(dev)
                track = getattr(dev, "canonical_parent", None) or track
            b.hotswap_target = dev if kind == "swap" else None
            app.view.show_view("Browser")
            app.view.show_view("Detail/DeviceChain")
        except Exception as e:
            self.log_message("DM1000HUI: browse failed: %s" % e)
            return
        roots = self._browse_roots(kind, dev, track)
        _SHARED.browse = {"kind": kind, "dev": dev, "track": track, "slot": _SHARED.active_slot,
                          "stack": [["", roots, 0]],
                          "find": kind == "swap", "reload": False, "key": key or kind,
                          "autoload": key == "compare" and kind == "swap", "auto": None, "loaded": None, "exit": False}
        self.log_message("DM1000HUI: browse (%s) %s" % (kind, self._name(dev)))
        self._browse_refresh()

    def _browse_find_current(self):
        # Hot-swap: open the lists down to the device's current preset (Live marks the path).
        br = _SHARED.browse
        br["find"] = False
        for _ in range(10):
            level = br["stack"][-1]
            hit = None                          # prefer a folder on the path over a loadable entry
            for want in (("folder", "device"), ("load",)):
                for i, e in enumerate(level[1]):
                    if e[1] in want and getattr(e[2], "is_selected", False):
                        hit = i
                        break
                if hit is not None:
                    break
            if hit is None:
                return
            level[2] = hit
            if level[1][hit][1] == "load":
                return
            entries = self._browse_entries(level[1][hit])
            if not entries:
                return
            br["stack"].append([level[1][hit][0], entries, 0])

    def _browse_find_clip(self):
        # Open the lists at the selected clip's sample: follow its file path through the
        # browser (User Library, Packs, Current Project, your folders, Samples).
        clip = self._detail_clip()
        path = getattr(clip, "file_path", "") if clip is not None and getattr(clip, "is_audio_clip", False) else ""
        comps = [c for c in path.replace("\\", "/").split("/") if c]
        if not comps:
            return
        br = _SHARED.browse
        top = br["stack"][0]
        want = [c.lower() for c in comps]
        for r, root in enumerate(top[1]):
            if root[1] != "folder":
                continue
            entries = self._browse_entries(root)
            names = [e[0].lower() for e in entries]
            for start in range(len(want)):
                if want[start] not in names:
                    continue
                levels, ok = [[root[0], entries, names.index(want[start])]], True
                for comp in want[start + 1:]:
                    cur = levels[-1][1][levels[-1][2]]
                    sub = self._browse_entries(cur)
                    subnames = [e[0].lower() for e in sub]
                    if comp not in subnames:
                        ok = False
                        break
                    levels.append([cur[0], sub, subnames.index(comp)])
                if ok:
                    top[2] = r
                    br["stack"] = [top] + levels
                    br["loaded"] = (levels[-1][1][levels[-1][2]][1], levels[-1][1][levels[-1][2]][2])
                    return

    def _browse_stop(self):
        if _SHARED.browse is None:
            return
        _SHARED.browse = None
        _SHARED.browse_quiet = time.time() + 1.5      # the loaded device may report in just after
        try:
            self._browser().hotswap_target = None
        except Exception:
            pass
        try:
            self._browser().filter_type = Live.Browser.FilterType.disabled
        except Exception:
            pass
        self._browse_refresh()

    def _browse_refresh(self):
        _SHARED.overlay_until = 0.0
        for inst in list(_SHARED.instances):
            inst._send_names()

    def _browse_turn(self, delta):
        br = _SHARED.browse
        level = br["stack"][-1]
        if level[1]:
            level[2] = max(0, min(len(level[1]) - 1, level[2] + delta))
            e = level[1][level[2]]
            if br["autoload"] and e[1] in ("load", "preset"):
                br["auto"] = (time.time() + BROWSE_AUTO_DELAY, level, level[2])
            else:
                br["auto"] = None
        _SHARED.overlay_until = 0.0

    def _browse_back(self):
        st = _SHARED.browse["stack"]
        if len(st) > 1:
            st.pop()
        _SHARED.overlay_until = 0.0

    def _browse_open(self):
        br = _SHARED.browse
        level = br["stack"][-1]
        if not level[1]:
            return
        e = level[1][level[2]]
        if e[1] in ("load", "preset"):
            if br["kind"] in ("swap", "clip"):
                if br["loaded"] != (e[1], e[2]):
                    self._browse_load(e, quiet=True)
                br["exit"] = True               # push on an entry: load it and finish browsing
                return
            self._browse_load(e)
            return
        entries = self._browse_entries(e)
        if entries:
            br["stack"].append([e[0], entries, 0])
            level = br["stack"][-1]
            if br["autoload"] and entries[0][1] in ("load", "preset"):
                br["auto"] = (time.time() + BROWSE_AUTO_DELAY, level, 0)   # COMPARE: load the first
        else:
            self._joy_message("%s: empty" % e[0], "")
        _SHARED.overlay_until = 0.0 if entries else _SHARED.overlay_until

    def _browse_load(self, e, quiet=False):
        br = _SHARED.browse
        br["auto"] = None
        br["loaded"] = (e[1], e[2])
        br["loaded_name"] = e[0]
        b = self._browser()
        try:
            if br["kind"] == "clip":
                slot = br["clipslot"]
                song = self.song()
                if slot is not None and song.view.highlighted_clip_slot != slot:
                    song.view.highlighted_clip_slot = slot      # Live loads into the selected slot
                old = slot.clip if slot is not None and slot.has_clip else None
                # COMPARE: if the clip there was playing, keep playing with the new sample
                keep = br.get("key") == "compare" and old is not None and \
                    bool(getattr(old, "is_playing", False) or getattr(old, "is_triggered", False))
                b.load_item(e[2])
                if slot is not None:                            # show the new clip once it is there
                    _SHARED.show_slot = (slot, time.time() + 3.0, keep, old)
                if not quiet:
                    self._joy_message("Loaded %s" % e[0], "turn: next, push: load, EFFECT: done")
            elif br["kind"] == "swap":
                if e[1] == "preset":
                    br["dev"].selected_preset_index = e[2]
                else:
                    if b.hotswap_target != br["dev"]:
                        b.hotswap_target = br["dev"]
                    b.load_item(e[2])
                    br["reload"] = True             # the device is replaced: pick up the new one
                if not quiet:                       # (auto-load: the list stays on screen)
                    self._joy_message("Loaded %s" % e[0], "turn: next, push: load, EFFECT: done")
            else:
                dev, track = br["dev"], br["track"]
                mode = getattr(getattr(Live, "Track", None), "DeviceInsertMode", None)
                if dev is not None:
                    self.song().view.select_device(dev)
                if mode is not None and track is not None and dev is not None:
                    track.view.device_insert_mode = mode.selected_right
                try:
                    b.load_item(e[2])
                finally:
                    if mode is not None and track is not None:
                        track.view.device_insert_mode = mode.default
                self._joy_message("Inserted %s" % e[0], "")
                self._browse_stop()
            self.log_message("DM1000HUI: browser loaded %s" % e[0])
        except Exception as ex:
            self.log_message("DM1000HUI: browser load failed: %s" % ex)
            self._joy_message("Could not load %s" % e[0], "")

    def _browse_tick(self):
        # After a hot-swap the device object is new: follow it (and keep its slot).
        br = _SHARED.browse
        if br is None:
            return
        if br["find"]:
            self._browse_find_current()
        dev = br["dev"]
        try:
            dev.name
            alive = True
        except Exception:
            alive = False
        if br["kind"] == "swap" and (br["reload"] or not alive):
            new = self._selected_device()
            if new is None or new == dev and not alive:
                if not alive:
                    self._browse_stop()
                return
            br["reload"] = False
            br["dev"] = new
            if br["slot"] is not None and 0 <= br["slot"] < 8:
                _SHARED.slots[br["slot"]] = new
                _SHARED.active_slot = br["slot"]
            try:
                self._browser().hotswap_target = new
            except Exception:
                pass
        if br["exit"] and not br["reload"]:
            self._browse_stop()
            if br.get("loaded_name") and br.get("key") != "compare":   # COMPARE: you heard it
                self._joy_message("Loaded %s" % br["loaded_name"], "")
            return
        auto = br.get("auto")
        if auto and not br["reload"] and time.time() >= auto[0]:
            due, level, idx = auto
            br["auto"] = None
            e = level[1][idx] if idx < len(level[1]) else None
            if br["stack"] and br["stack"][-1] is level and level[2] == idx and e is not None \
                    and br["loaded"] != (e[1], e[2]):          # still resting there, not loaded yet
                self._browse_load(e, quiet=True)

    def _browse_lines(self):
        br = _SHARED.browse
        st = br["stack"]
        level = st[-1]
        items = level[1]
        if not items:
            return ("%s: (empty)" % level[0], "Tab left: back")
        k = level[2]
        count = " %d/%d" % (k + 1, len(items))
        path = " > ".join(l[0] for l in st[1:])
        if not path and br["kind"] == "clip":
            path = "into the slot below:" if br.get("key") == "insert" else "into this slot:"
        if not path:
            path = ("%s:" % self._name(br["dev"])) if br["kind"] == "swap" else \
                ("after %s:" % self._name(br["dev"]) if br["dev"] is not None else "on this track:")
        if br["kind"] == "clip":
            head = "%s %s" % ({"compare": "SAMPLES"}.get(br.get("key"), "SAMPLE"), path)
        else:
            head = "%s %s" % ("INSERT" if br["kind"] == "insert" else
                              {"compare": "PRESETS"}.get(br.get("key"), "SWAP"), path)
        width = 40 - len(count)
        if len(head) > width:
            head = ".." + head[-(width - 2):]
        def label(e, n):
            t = e[0] + (">" if e[1] not in ("load", "preset") else "")
            return t[:n]
        prev = label(items[k - 1], 11) if k > 0 else ""
        nxt = label(items[k + 1], 11) if k + 1 < len(items) else ""
        cur = "[" + label(items[k], 14) + "]"
        return (head.ljust(width) + count, (prev.rjust(11) + " " + cur.center(16) + " " + nxt.ljust(11))[:40])

    def _send_browse_led(self):
        # Insert page: ASSIGN flashes while hot-swap browsing, INSERT while insert browsing.
        br = _SHARED.browse
        flash = (self._tick // ON_FLASH_TICKS) % 2 == 0
        self._led_log = False
        key = br.get("key") if br is not None else None
        self._send_led(ZONE_PARAM, PE_ASSIGN, key in ("assign", "effect") and flash)
        self._send_led(ZONE_PARAM, PE_COMPARE, key == "compare" and flash)
        self._send_led(ZONE_PARAM, PE_INSERT, (key == "insert" or _SHARED.new_clip is not None) and flash)
        self._led_log = True
