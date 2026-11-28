# Input / Output patch modes: each V-pot chooses its track's input or output routing.
import json
import math
import time
import Live
from .settings import *
from .shared import _SHARED, _flag, _set_flag, _sends
from .clipparam import (ClipParam, clip_params, CLIP_PARAMS_AUDIO, CLIP_PARAMS_MIDI, _length_steps,
                        _bar_beats, _bbs, _note_name, _get_notes, _put_notes, _offbeat,
                        _note_measure, _note_step)


class PatchMixin(object):
    def _patch_kind(self):
        return "input" if _SHARED.mode == MODE_INPUT else "output"

    def _routing(self, t, kind, channel=False):
        # (available list, current) for a track's input/output routing type or channel.
        what = "%s_routing_%s" % (kind, "channel" if channel else "type")
        try:
            return list(getattr(t, "available_" + what + "s")), getattr(t, what)
        except Exception:
            return [], None

    def _patch_turn(self, t, step):
        # One step through the track's routing types (OPTION/ALL held: through the channels).
        if t is None:
            return
        kind = self._patch_kind()
        channel = (_SHARED.patch_menu == 1) != bool(_SHARED.option)   # OPTION/ALL: the other menu
        items, cur = self._routing(t, kind, channel)
        if not items:
            return
        names = [getattr(i, "display_name", "") for i in items]
        cname = getattr(cur, "display_name", None)
        i = names.index(cname) if cname in names else 0
        j = max(0, min(len(items) - 1, i + step))
        _SHARED.patch_last = t
        if j != i:
            try:
                setattr(t, "%s_routing_%s" % (kind, "channel" if channel else "type"), items[j])
            except Exception as e:
                self.log_message("DM1000HUI: patch failed: %s" % e)
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                for st in range(NUM_STRIPS):
                    inst._send_knob(st)
                inst._send_names()

    def _menu2_usable(self):
        # Is there anything to choose in the second menu (Live greys it out otherwise)?
        # Judged on the last track turned; before that, on any track on the faders.
        kind = self._patch_kind()
        def usable(t):
            items = self._routing(t, kind, True)[0] if t is not None else []
            return len([i for i in items if getattr(i, "display_name", "")]) >= 2
        if _SHARED.patch_last is not None:
            try:
                return usable(_SHARED.patch_last)
            except Exception:
                pass
        return any(usable(inst._track(st)) for inst in _SHARED.instances if inst._unit is not None
                   for st in range(NUM_STRIPS))

    def _patch_ring(self, t):
        if t is None:
            return 0
        items, cur = self._routing(t, self._patch_kind(), _SHARED.patch_menu == 1)
        if len(items) < 2:
            return 0
        names = [getattr(i, "display_name", "") for i in items]
        cname = getattr(cur, "display_name", None)
        i = names.index(cname) if cname in names else 0
        return 0x20 + int(round(i / float(len(items) - 1) * 10)) + 1

    def _patch_lines(self):
        kind = self._patch_kind()
        t = _SHARED.patch_last
        menu = _SHARED.patch_menu
        if t is None:
            return ("%s PATCH %s: turn an encoder" % (kind.upper(), "menu 1" if menu == 0 else "menu 2"),
                    "key again: %s" % ("menu 2" if menu == 0 else "exit"))
        try:
            name = t.name
        except Exception:
            _SHARED.patch_last = None
            return ("", "")
        rtype = self._routing(t, kind)[1]
        rchan = self._routing(t, kind, True)[1]
        source = getattr(rtype, "display_name", "-") or "-"
        label = " %s: " % ("In" if kind == "input" else "Out")
        # the routing name is shown in full; the track name gets what is left (at most 10)
        room = max(4, min(10, 40 - 1 - len(label) - len(source)))
        if len(name) > room:
            name = self._short(name, room).strip()
        return ("%s%s%s%s" % (">" if menu == 0 else " ", name, label, source),
                "%sChannel: %s" % (">" if menu == 1 else " ", getattr(rchan, "display_name", "-")))
