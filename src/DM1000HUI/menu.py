# The settings menu on [F1], in every mode: groups of up to four settings, one group at a time
# on the 2x40 over the 4 knobs below it. The knobs (or the V-pots: 16 settings, four groups,
# at a time, like the parameters in device mode) change the values; [INC] / [DEC] and Tab
# Scroll move from group to group; [F1] again (or a V-pot push) closes it. Reopening it shows
# the group last used there. The step editor puts its own groups (NOTES, STEPS) first. In NOTES,
# SELECT under Key or Scale takes Live 12's key and scale.
import Live
from .settings import *
from .shared import _SHARED, _flag
from .stepdefs import *
from .stepdefs import _setting_text
from .stepview import StepCell
from .pagetools import PAGE_TOOLS, PAGE_TOOL_NAMES

# (strip name, 2x40 name, in the step editor only, items). An item is a key handled below,
# or a field of STEP_SETTINGS (the step editor's settings, stored in the clip's name).
MENU_GROUPS = (("TIME", "Time", False, ("tempo", "groove", "swing", "metro")),
               ("LNCH", "Launch", False, ("launchq", "newlen", "newplay")),
               ("REC", "Record", False, ("recq", "overdub", "autoarm")),
               ("NOTE", "Notes", True, ("step_key", "step_scale", "step_lock", "step_defvel")),
               ("STEP", "Steps", True, ("step_grid", "step_deflen", "follow", "drum")),
               ("PAGE", "Page", True, PAGE_TOOLS),
               ("DRUM", "Drum", True, ("dr_hits", "dr_rot", "dr_write", "dr_clear")))
MENU_ITEMS = {"tempo": ("Tmpo", "Tempo"), "groove": ("Grov", "Groove"), "swing": ("Swng", "Swing"),
              "metro": ("Metr", "Metronome"), "launchq": ("LQnt", "Launch Q"),
              "newlen": ("NLen", "New clip"), "newplay": ("Play", "Play new"),
              "recq": ("RQnt", "Rec Quant"), "overdub": ("OvDb", "Overdub"),
              "autoarm": ("Auto", "Auto Arm"), "follow": ("Folw", "Follow"),
              "drum": ("Drum", "Drum view")}
MENU_ITEMS.update(PAGE_TOOL_NAMES)
MENU_ITEMS.update({"dr_hits": ("Hits", "Hits"), "dr_rot": ("Rot", "Rotate"),
                   "dr_write": ("Wrte", "Write row"), "dr_clear": ("Clr", "Clear row")})
MENU_SWITCHES = ("metro", "newplay", "overdub", "autoarm", "follow", "step_lock", "drum")
LAUNCH_Q = ("None", "8 Bars", "4 Bars", "2 Bars", "1 Bar", "1/2", "1/2T", "1/4", "1/4T",
            "1/8", "1/8T", "1/16", "1/16T", "1/32")
REC_Q = ("None", "1/4", "1/8", "1/8T", "1/8+T", "1/16", "1/16T", "1/16+T", "1/32")
TEMPO_MIN, TEMPO_MAX = 20.0, 999.0
GROOVE_MAX = 1.3125         # Live's groove amount goes to 131 %


def _enum(kind, i):
    # Value i of Live's enum Live.Song.<kind> (Quantization ...), or plain i if not available.
    try:
        return getattr(Live.Song, kind).values[i]
    except Exception:
        return i


class MenuMixin(object):
    # ---- which groups and items ----
    def _menu_groups(self):
        # The step editor's own groups come first there. On a Drum Rack track STEPS gets the Drum
        # switch, and the drum view has no NOTES group (pads have fixed notes).
        if _SHARED.mode != MODE_STEP:
            return [g for g in MENU_GROUPS if not g[2]]
        drums = bool(self._drum_pads())
        audio = self._audio_view()
        out = []
        for g in MENU_GROUPS:
            if audio:                           # the audio view: no notes, so no NOTES / DRUM,
                if g[0] in ("NOTE", "DRUM"):    # new-step length or Octave
                    continue
                g = g[:3] + (tuple(x for x in g[3] if x not in ("step_deflen", "drum", "pg_octave")),)
                out.append(g)
                continue
            if g[0] == "NOTE" and drums and not _SHARED.drum_off:
                g = g[:3] + (("step_defvel",),)     # (pads have fixed notes: only Default velocity)
            if g[0] == "DRUM" and not (drums and not _SHARED.drum_off):
                continue                        # (the drum view only)
            if "drum" in g[3] and not drums:
                g = g[:3] + (tuple(x for x in g[3] if x != "drum"),)
            if "pg_octave" in g[3] and drums and not _SHARED.drum_off:
                g = g[:3] + (tuple(x for x in g[3] if x != "pg_octave"),)   # (pads have fixed notes)
            out.append(g)
        return [g for g in out if g[2]] + [g for g in out if not g[2]]

    def _menu_index(self):
        # The group shown (remembered by name, kept per place: editor / elsewhere).
        groups = self._menu_groups()
        name = _SHARED.menu_page.get(_SHARED.mode == MODE_STEP)
        for i, g in enumerate(groups):
            if g[0] == name:
                return i
        return 0

    def _menu_group(self):
        return self._menu_groups()[self._menu_index()]

    def _menu_show(self, i):
        groups = self._menu_groups()
        i = max(0, min(len(groups) - 1, i))
        _SHARED.menu_page[_SHARED.mode == MODE_STEP] = groups[i][0]

    def _menu_slot_item(self, slot):
        # V-pot slot 0-15 (unit + strip): the item it edits, or None. The V-pots show the four
        # groups holding the current one (groups 1-4, then 5-8).
        groups = self._menu_groups()
        gi = (self._menu_index() // 4) * 4 + slot // 4
        if not 0 <= gi < len(groups):
            return None, None
        items = groups[gi][3]
        return (gi, items[slot % 4]) if slot % 4 < len(items) else (gi, None)

    # ---- open / close ----
    def _menu_key(self):
        # [F1]: open / close (OPTION + [F1] = joystick assign; while assigning: cancel).
        if _SHARED.joy_learn is not None or _SHARED.option:
            self._joy_assign_key()
            return
        if _SHARED.menu:
            self._menu_close()
        else:
            _SHARED.menu = True
            _SHARED.overlay_until = 0.0
            _SHARED.step_settings_before = (_SHARED.step_lock, _SHARED.step_key, _SHARED.step_scale)
        self._menu_refresh()

    def _menu_close(self):
        if not _SHARED.menu:
            return
        _SHARED.menu = False
        if _SHARED.mode == MODE_STEP:
            self._step_settings_closed()
        self._menu_refresh()

    def _menu_refresh(self):
        for inst in list(_SHARED.instances):
            if inst._unit is not None:
                inst._knob_cache = [None] * NUM_STRIPS
                inst._send_names()

    def _menu_move(self, d):
        # [INC] / [DEC], Tab Scroll: the next / previous group.
        self._menu_show(self._menu_index() + d)
        self._menu_refresh()

    # ---- turning ----
    def _menu_vpot(self, slot, clicks):
        gi, item = self._menu_slot_item(slot)
        if item is None:
            return
        if gi != self._menu_index():
            self._menu_show(gi)                 # the 2x40 shows the group of the V-pot turned
            self._menu_refresh()
        self._menu_turn(item, clicks)

    def _menu_enter(self, k):
        # SELECT k (the ENTER box under knob k): run a page tool, or flip an on / off setting.
        items = self._menu_group()[3]
        if k >= len(items):
            return
        item = items[k]
        if item.startswith("pg_"):
            self._page_tool_enter(item)
        elif item.startswith("dr_"):
            self._drum_menu_enter(item)
        elif item in ("step_key", "step_scale"):
            self._step_key_from_live()          # SELECT under Key / Scale: Live's key and scale
        elif item in MENU_SWITCHES:
            cell = self._menu_cell(item)
            self._menu_turn(item, -1 if cell is not None and cell.value > 0.5 else 1)

    def _menu_knob(self, k, clicks):
        items = self._menu_group()[3]
        if k < len(items):
            self._menu_turn(items[k], clicks)

    def _menu_turn(self, item, clicks):
        if item.startswith("step_"):
            self._step_setting_turn(item, clicks)
            return
        if item.startswith("pg_"):
            self._page_tool_turn(item, 1 if clicks > 0 else -1)
            return
        if item.startswith("dr_"):
            self._drum_menu_turn(item, 1 if clicks > 0 else -1)
            return
        song = self.song()
        d = 1 if clicks > 0 else -1
        fine = _SHARED.option or _SHARED.alt
        try:
            if item == "tempo":                 # 1 BPM per click (fast turns: more), OPTION 0.1
                step = 0.1 * d if fine else float(clicks)
                song.tempo = max(TEMPO_MIN, min(TEMPO_MAX, round(song.tempo + step, 2)))
            elif item == "groove":
                song.groove_amount = max(0.0, min(GROOVE_MAX, song.groove_amount + d * (0.01 if fine else 0.05)))
            elif item == "swing":
                song.swing_amount = max(0.0, min(1.0, song.swing_amount + d * (0.01 if fine else 0.05)))
            elif item == "metro":
                song.metronome = d > 0
            elif item == "launchq":
                i = max(0, min(len(LAUNCH_Q) - 1, int(song.clip_trigger_quantization) + d))
                song.clip_trigger_quantization = _enum("Quantization", i)
            elif item == "recq":
                i = max(0, min(len(REC_Q) - 1, int(song.midi_recording_quantization) + d))
                song.midi_recording_quantization = _enum("RecordingQuantization", i)
            elif item == "newlen":              # 1-16 bars (ALT/FINE held: beats), as INSERT's menu
                n, beats = _SHARED.new_clip_len
                _SHARED.new_clip_len = (max(1, min(NEW_CLIP_MAX, n + d)), bool(_SHARED.alt))
            elif item == "newplay":
                _SHARED.new_clip_play = d > 0
            elif item == "overdub":
                song.arrangement_overdub = d > 0
            elif item == "autoarm":
                song.session_automation_record = d > 0
            elif item == "follow":
                _SHARED.step_follow = d > 0
            elif item == "drum":
                if _SHARED.drum_off != (d < 0):
                    _SHARED.drum_off = d < 0
                    _SHARED.step_settings_dirty = True     # stored in the clip's name on close
                    _SHARED.step_layer = L_LEN if not _SHARED.drum_off else L_NOTE
                    _SHARED.step_cache = None
                    self._drum_refresh()
        except Exception as e:
            self.log_message("DM1000HUI: menu %s failed: %s" % (item, e))

    # ---- showing ----
    def _menu_cell(self, item):
        # The item as a cell: StepCell(name, value text, 0-1 position for rings).
        if item is None:
            return None
        if item.startswith("step_"):
            for short, name, field, count, wraps in STEP_SETTINGS:
                if field == item:
                    v = int(getattr(_SHARED, field))
                    return StepCell(name, _setting_text(field, v), v / float(count - 1))
            return None
        song = self.song()
        name = MENU_ITEMS[item][1]
        if item.startswith("pg_"):
            return StepCell(name, self._page_tool_text(item), 0.0)
        if item.startswith("dr_"):
            return StepCell(name, *self._drum_menu_cell(item))
        try:
            if item == "tempo":
                t = song.tempo
                return StepCell(name, ("%.2f" % t).rstrip("0").rstrip("."), (t - 60.0) / 140.0)
            if item == "groove":
                return StepCell(name, "%d%%" % round(song.groove_amount * 100), song.groove_amount / GROOVE_MAX)
            if item == "swing":
                return StepCell(name, "%d%%" % round(song.swing_amount * 100), song.swing_amount)
            if item == "metro":
                return self._menu_switch(name, _flag(song, "metronome"))
            if item == "launchq":
                i = int(song.clip_trigger_quantization)
                return StepCell(name, LAUNCH_Q[i] if 0 <= i < len(LAUNCH_Q) else "?", i / 13.0)
            if item == "recq":
                i = int(song.midi_recording_quantization)
                return StepCell(name, REC_Q[i] if 0 <= i < len(REC_Q) else "?", i / 8.0)
            if item == "newlen":
                n, beats = _SHARED.new_clip_len
                return StepCell(name, "%d %s%s" % (n, "beat" if beats else "bar", "" if n == 1 else "s"),
                                (n - 1) / float(NEW_CLIP_MAX - 1))
            if item == "newplay":
                return self._menu_switch(name, _SHARED.new_clip_play)
            if item == "overdub":
                return self._menu_switch(name, _flag(song, "arrangement_overdub"))
            if item == "autoarm":
                return self._menu_switch(name, _flag(song, "session_automation_record"))
            if item == "follow":
                return self._menu_switch(name, _SHARED.step_follow)
            if item == "drum":
                return self._menu_switch(name, not _SHARED.drum_off)
        except Exception:
            pass
        return StepCell(name, "-", 0.0)

    def _menu_switch(self, name, on):
        cell = StepCell(name, "on" if on else "off", 1.0 if on else 0.0)
        cell.is_quantized = True                # the knob's ENTER box lights when on
        return cell

    def _menu_cells(self):
        items = self._menu_group()[3]
        return [self._menu_cell(items[k]) if k < len(items) else None for k in range(4)]

    def _menu_scribble(self, s):
        gi, item = self._menu_slot_item(self._unit + s)
        if item is None:
            return "    "
        if item.startswith("step_"):
            for short, name, field, count, wraps in STEP_SETTINGS:
                if field == item:
                    return short[:4].ljust(4)
        return MENU_ITEMS[item][0][:4].ljust(4)

    def _menu_ring(self, s):
        gi, item = self._menu_slot_item(self._unit + s)
        return self._menu_cell(item)

    def _menu_short(self):
        return self._menu_group()[0][:4].ljust(4)

    def _menu_pos_tag(self):
        return "%d/%d" % (self._menu_index() + 1, len(self._menu_groups()))

    def _menu_lines(self):
        top, bottom = "", ""
        for p in self._menu_cells():
            if p is None:
                top += " " * 10
                bottom += " " * 10
            else:
                top += p.name[:9].ljust(10)
                bottom += p.str_for_value(p.value)[:9].ljust(10)
        return (top, self._with_pos(bottom))
