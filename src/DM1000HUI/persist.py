# Saved with the Live Set: device slots, custom banks, joystick pair, clip grid. Also
# forgetting the previous Set's objects when a new Set loads.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class StateMixin(object):
    # Live keeps data a script stores in the Song and writes it into the .als when you save, so
    # nothing here needs to know when the Set is saved. Devices are stored by where they are
    # (track, position in the chain, inside racks) with their name, and found again on load; if
    # the name no longer matches there, a device with that name elsewhere is used if it is unique.
    def _is_track(self, obj):
        return type(obj).__name__ == "Track" or hasattr(obj, "clip_slots")

    def _track_ref(self, track):
        song = self.song()
        for kind, tracks in (("t", song.tracks), ("r", song.return_tracks)):
            for i, t in enumerate(tracks):
                if t == track:
                    return [kind, i]
        if track == song.master_track:
            return ["m", 0]
        return None

    def _dev_ref(self, dev):
        try:
            path, obj = [], dev
            for _ in range(16):
                parent = obj.canonical_parent
                path.insert(0, list(parent.devices).index(obj))
                if self._is_track(parent):
                    tr = self._track_ref(parent)
                    return {"t": tr, "p": path, "n": dev.name} if tr is not None else None
                rack = parent.canonical_parent             # parent is a rack chain
                path.insert(0, list(rack.chains).index(parent))
                obj = rack
        except Exception:
            pass
        return None

    def _param_ref(self, p):
        try:
            dev = p.canonical_parent
            ref = self._dev_ref(dev)
            if ref is None:
                return None
            return {"d": ref, "i": list(dev.parameters).index(p), "n": p.name}
        except Exception:
            return None

    def _all_devices(self):
        song = self.song()
        out = []
        def walk(devices):
            for d in devices:
                out.append(d)
                for c in getattr(d, "chains", []) or []:
                    walk(c.devices)
        for t in list(song.tracks) + list(song.return_tracks) + [song.master_track]:
            try:
                walk(t.devices)
            except Exception:
                pass
        return out

    def _find_dev(self, ref):
        if not ref:
            return None
        song = self.song()
        dev = None
        try:
            kind, i = ref["t"]
            track = song.tracks[i] if kind == "t" else song.return_tracks[i] if kind == "r" else song.master_track
            p = ref["p"]
            dev = track.devices[p[0]]
            for k in range(1, len(p), 2):
                dev = dev.chains[p[k]].devices[p[k + 1]]
        except Exception:
            dev = None
        if dev is not None and dev.name == ref.get("n"):
            return dev
        same = [d for d in self._all_devices() if d.name == ref.get("n")]
        return same[0] if len(same) == 1 else None

    def _find_param(self, ref):
        if not ref:
            return None
        dev = self._find_dev(ref.get("d"))
        if dev is None:
            return None
        params = list(dev.parameters)
        i = ref.get("i", -1)
        if 0 <= i < len(params) and params[i].name == ref.get("n"):
            return params[i]
        same = [q for q in params if q.name == ref.get("n")]
        return same[0] if same else None

    def _state_snapshot(self):
        joy = None
        if _SHARED.joy_map:
            dev, px, py = _SHARED.joy_map[0]
            joy = {"x": self._param_ref(px), "y": self._param_ref(py), "on": bool(_SHARED.joy_on)}
        return json.dumps({"v": 1,
                           "slots": [self._dev_ref(d) if d is not None else None for d in _SHARED.slots],
                           "custom": [self._param_ref(p) if p is not None else None for p in _SHARED.custom],
                           "bank": _SHARED.cust_bank, "joy": joy, "grid": _SHARED.clip_grid,
                           "lanes": self._lanes_snapshot()},
                          sort_keys=True)

    def _forget_set(self):
        # The shared state outlives a Set (it is kept between script restarts). Anything that
        # points at the old Set's devices, parameters, tracks or clips is now dead: using it
        # makes Live raise an error (and an error while starting stops the script loading).
        _SHARED.dev = None
        _SHARED.dev_params = []
        _SHARED.lcd_group = 0
        _SHARED.selected = []
        _SHARED.held = {}
        _SHARED.patch_last = None
        _SHARED.cust_target = None
        _SHARED.cust_last = None
        _SHARED.cust_assign = False
        _SHARED.browse = None
        _SHARED.new_clip = None
        _SHARED.undo_open = None                # (the old Set's undo step is gone with it)
        _SHARED.lanes = []
        _SHARED.lane_sel = None
        _SHARED.lane_assign = None
        _SHARED.lane_cache = {}
        _SHARED.warp_cache = None
        _SHARED.step_cache = None
        _SHARED.step_clip_seen = None
        _SHARED.step_mem = {}
        _SHARED.step_sel = None
        _SHARED.step_solo = {}
        _SHARED.step_on = {}
        _SHARED.step_accent_mem = {}
        _SHARED.menu = False
        if _SHARED.mode == MODE_STEP:
            _SHARED.mode = MODE_PAN
        _SHARED.overlay = None
        _SHARED.overlay_until = 0.0
        _SHARED.joy_learn = None
        _SHARED.active_slot = None
        _SHARED.live_lock = None
        _SHARED.clip_seen = None
        _SHARED.clip_group = 0
        _SHARED.show_slot = None
        _SHARED.del_held = False
        _SHARED.dup_held = False
        _SHARED.repeat = None
        _SHARED.stepped = {}

    def _state_load(self):
        # Fresh from this Set's saved data (or empty if it has none).
        song = self.song()
        try:
            text = song.get_data(STATE_KEY, None)
        except Exception:
            text = None
        try:
            data = json.loads(text) if text else {}
        except Exception:
            data = {}
        _SHARED.slots = [self._find_dev(r) for r in (data.get("slots") or [None] * 8)][:8]
        _SHARED.slots += [None] * (8 - len(_SHARED.slots))
        _SHARED.active_slot = None
        custom = [self._find_param(r) for r in (data.get("custom") or [])][:16 * CUSTOM_BANKS]
        _SHARED.custom = custom + [None] * (16 * CUSTOM_BANKS - len(custom))
        _SHARED.cust_bank = max(0, min(CUSTOM_BANKS - 1, int(data.get("bank", 0) or 0)))
        _SHARED.clip_grid = max(0, min(len(QUANT_GRIDS) - 1, int(data.get("grid", 4) or 0)))
        _SHARED.joy_map = []
        joy = data.get("joy")
        if joy:
            px, py = self._find_param(joy.get("x")), self._find_param(joy.get("y"))
            if px is not None and py is not None:
                _SHARED.joy_map = [(px.canonical_parent, px, py)]
                _SHARED.joy_on = bool(joy.get("on", True))
        self._lanes_load(data.get("lanes"))
        _SHARED.state_text = self._state_snapshot()   # what is stored now: nothing to write yet
        try:
            _SHARED.set_id = song.get_data(STATE_ID_KEY, None)
        except Exception:
            _SHARED.set_id = None
        lost = len([r for r in (data.get("custom") or []) if r]) - len([p for p in custom if p])
        self.log_message("DM1000HUI: loaded from the Set: %d slots, %d custom V-pots%s%s" % (
            len([d for d in _SHARED.slots if d]), len([p for p in custom if p]),
            ", joystick pair" if _SHARED.joy_map else "",
            (" (%d not found)" % lost) if lost > 0 else ""))

    def _state_tick(self):
        # Every 2 s: a different Set opened? Then load its data. Otherwise store what changed.
        if self._tick % STATE_TICKS:
            return
        song = self.song()
        try:
            set_id = song.get_data(STATE_ID_KEY, None)
        except Exception:
            return
        if set_id != _SHARED.set_id:
            self._state_load()
            for inst in list(_SHARED.instances):
                inst._send_all_leds()
                inst._send_names()
            return
        text = self._state_snapshot()
        if text != _SHARED.state_text:
            if _SHARED.set_id is None:
                _SHARED.set_id = "%x" % int(time.time() * 1000)
                song.set_data(STATE_ID_KEY, _SHARED.set_id)
            song.set_data(STATE_KEY, text)
            _SHARED.state_text = text
