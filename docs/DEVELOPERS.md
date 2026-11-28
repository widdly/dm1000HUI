# Developer guide (1.0)

From "never seen this code" to "can add a feature or chase a bug". Assumes MIDI, mixing desks, Live and
basic Python; explains Live's remote-script API and the HUI protocol as far as the script needs them.

---

## 1. The big picture

```
 DM1000 (Remote Layer, "Pro Tools" HUI emulation)
   USB port n    <-> Control Surface "DM1000HUI"   -> DM1000HUI(c_instance, 0)    faders 1-8, display, master section
   USB port n+1  <-> Control Surface "DM1000HUI_2" -> DM1000HUI(c_instance, 8)    faders 9-16
   USB port n+2  <-> Control Surface "DM1000HUI_3" -> DM1000HUI(c_instance, None) joystick + ROUTING keys
```

- The DM1000 acts as two HUI units (8 strips each) plus a third port for the joystick and the SELECTED
  CHANNEL ROUTING keys. Live loads one instance of the `DM1000HUI` class per slot; `DM1000HUI_2` and
  `DM1000HUI_3` only import the class from `DM1000HUI` and pass a different offset.
- The offset is `self._unit`: `0` / `8` for the fader units, `None` for the joystick port. Strip `s`
  (0–7) of a unit is strip `unit + s` of the 16-strip window.
- Global output (2×40, counter, mode LEDs, transport LEDs) is sent by the unit-0 instance only. Global
  input that both fader ports receive is de-duplicated (`_dedupe`). Where one instance must act for all
  (envelope lanes, undo), the code looks up the unit-0 instance in `_SHARED.instances`.

### Shared state: `_SHARED` (shared.py)

The three instances share one state module, `sys.modules['dm1000hui_shared']`, with every field and its
default listed in `_SHARED_FIELDS`. It **outlives a Live Set**: when another Set opens, instances are
recreated but `_SHARED` stays, so `persist._forget_set()` clears every field that holds a Live object.
**A new `_SHARED` field holding a Live object must be reset in `_forget_set()`.**

### The modules (all in `DM1000HUI/`)

The class is assembled from mixins in `DM1000HUI.py`:

```
class DM1000HUI(StateMixin, TracksMixin, StripsMixin, SurfaceMixin, PatchMixin, CustomMixin,
                DeviceMixin, EditMixin, BrowserMixin, ClipMixin, TransportMixin, JoystickMixin,
                InputMixin, StepEditMixin, StepNotesMixin, StepViewMixin, StepLockMixin,
                StepPageMixin, MenuMixin, LauncherMixin, ControlSurface)
```

| Module | What |
|---|---|
| `DM1000HUI.py` | The class: `__init__`, MIDI map, the tick (`update_display`), `disconnect` |
| `settings.py` | `VERSION`, `DEBUG`, every key, timing and layout constant (user-editable) |
| `shared.py` | `_SHARED` and its field table; `_flag` / `_set_flag` helpers |
| `controls.py` | All input: `receive_midi` → `_rx_*` per control, `_switch` + key tables, `_strip_key`, modifiers |
| `surface.py` | All output except faders/rings: LEDs, meters, names, 2×40, counter, full resend |
| `strips.py` | Faders and rings per mode, flip, dB scale, motor echo handling, `_set_mode` |
| `tracks.py` | 16-track window, selection, pin, fold, [ON]/[SOLO]/arm |
| `device.py` | Device mode: blue hand, pages, ROUTING slots, Live's lock, Insert-page keys |
| `custom.py`, `patch.py`, `browser.py`, `edit.py`, `joystick.py`, `transport.py` | Custom mode, input/output routing, browser, delete/duplicate, joystick, transport and DAW keys |
| `clip.py`, `clipparam.py` | Clip mode, INSERT's new-clip menu; `ClipParam` (clip settings shaped like device parameters) |
| `launcher.py` | Clip mode's launcher view |
| `menu.py` | The [F1] settings menu |
| `stepdefs.py` | Step editor tables: scales, chords, grids, layers, lengths, rolls, settings, the name tag |
| `stepedit.py` | Step editor: enter / leave / follow the clip, desk input |
| `stepnotes.py` | Reading / writing the clip's notes, edits, chords, scale guess / snap, undo grouping |
| `stepview.py` | What the editor shows; proxies (`StepVelocity`, `StepLane`, `StepRing`, `StepCell`) |
| `steplock.py` | Clip envelope lanes ("locks" in the code) |
| `pagetools.py` | Page tools and Page follow |
| `drum.py` | The step editor's drum view (Drum Rack tracks) |
| `audio.py` | The step editor's audio view (audio clips): lane kit, Volume lane, step mute |
| `warp.py` | The audio view's Nudge: the clip's warp markers (calls in `liveapi.py`) |
| `persist.py` | Data saved in the Set; `_forget_set` |
| `liveapi.py` | Live calls that need care: every read / write of a clip's notes, the warp-marker calls; `api_report()` for the log |

---

## 2. Live's remote-script API (the parts used)

The script targets **Live 12** only. Scripts run in **Python 3** inside
Live: **3.7 on Live 12.0** (12.0.10 logs it), so no walrus, positional-only parameters, `f"{x=}"` or other 3.8+
syntax and library calls (`harness/py37.py` checks the syntax). Output only in `Log.txt`. The startup log names the Live and Python versions.

**Notes (`liveapi.py`).** Every module reads and writes notes only through `notes_get / notes_remove /
notes_add / notes_all / notes_replace_all`, which take and return `[pitch, time, duration, velocity, mute, probability]`
lists. Underneath: `get_notes_extended / remove_notes_extended` (always with keywords: `from_time,
from_pitch, time_span, pitch_span`), `add_new_notes` with `Live.Clip.MidiNoteSpecification`, and
`get_all_notes_extended / remove_notes_by_id` for every note. Notes come back with a float velocity; the
code rounds where it needs an int. The harness's mock clips (`harness/xnotes.py`) have only these calls.

| Concept | Here |
|---|---|
| `ControlSurface` (`_Framework`) | Base class: `song()`, `log_message()`, `component_guard()`, `update_display()`, `receive_midi()` |
| `build_midi_map()` | Live only delivers CCs / notes the script forwards (SysEx always arrives) |
| `update_display()` | Called about every 100 ms: the script's tick |
| `_send_midi(bytes, False)` | Send; `False` = not "optimized", so Live doesn't coalesce bursts (LED bursts were lost otherwise) |
| Song | `tracks`, `return_tracks`, `master_track`, `scenes`, `view.selected_track / detail_clip / highlighted_clip_slot / selected_parameter`, `tempo`, `groove_amount`, `swing_amount`, `clip_trigger_quantization`, `midi_recording_quantization`, `begin_undo_step / end_undo_step`, `get_data / set_data`, Live 12's scale: `root_note`, `scale_intervals`, `scale_name`, `scale_mode` (song-level; no per-clip scale in 12.0) |
| Clip (MIDI) | notes through `liveapi.py` (above), `view.grid_quantization / grid_is_triplet`, `automation_envelope(p)`, `clear_envelope(p)`, `create_automation_envelope(p)` |
| Clip (audio, Live 11+) | `warp_markers` (`.beat_time` in clip beats, `.sample_time` in **seconds**), `add_warp_marker(Live.Clip.WarpMarker(beat_time=, sample_time=))`, `move_warp_marker(beat_time, distance)`, `beat_to_sample_time(b)` (samples), `sample_rate`, `sample_length`, `warping` (from the decompiled MxDCore) |
| AutomationEnvelope | `insert_step(time, length, value)` (replaces that time range), `value_at_time(t)`; no breakpoint delete |
| ClipSlot | `fire()` (launch with global quantization; on an empty slot: stop the track, or record if armed), `has_clip`, `clip`, `is_triggered`, `create_clip(length)` |

Rules of thumb: change Live from the tick, not from inside a listener; a deleted Live object raises when
touched, so wrap risky reads in `try`; Live's own scripts (decompiled, *gluon/AbletonLive12_MIDIRemoteScripts*,
e.g. `_MxDCore/LomTypes.py`) are the reference for what exists.

---

## 3. The HUI protocol as the DM1000 speaks it

All on MIDI channel 1 except the joystick port.

| Direction | Bytes | Meaning |
|---|---|---|
| host → desk | `90 00 00` | Ping (every `PING_TICKS`) |
| desk → host | `90 00 7F` | Ping reply; missing replies = offline |
| desk → host | `B0 0F zz`, `B0 2F 4p` / `0p` | Switch: zone `zz`, port `p` down / up |
| host → desk | `B0 0C zz`, `B0 2C 4p` / `0p` | LED zone `zz`, port `p` on / off |
| both | `B0 0s mm`, `B0 2s ll` | Fader `s`, 14-bit MSB then LSB |
| desk → host | `B0 4s vv` | V-pot `s`, relative: bit 6 clockwise, bits 0–5 amount (8 per click) |
| host → desk | `B0 1s vv` | V-pot ring (`0x1x` boost/cut, `0x2x` wrap) |
| host → desk | `A0 0s xy` | Meter strip `s`, side `x`, level `y` 0–12 |
| host → desk | `F0 00 00 66 05 00 10 cc …` | 4-character strip name `cc` (cell 8 = SELECT ASSIGN) |
| host → desk | `… 05 00 11 …` / `… 05 00 12 cc …` | Counter digits / 2×40 cell (8 cells of 10) |
| desk → host | `B0 0D vv` | Parameter wheel (only while SCRUB / SHUTTLE is lit) |
| desk → host | `B0 48–4B vv` | The 4 knobs under the display (relative) |
| host → desk | `B0 18–1B vv` | Their ring indicators |
| desk → host | `B0 4C vv` | Tab Scroll |

| Zone | Ports |
|---|---|
| `00`–`07` | Strip: 0 touch, 1 [SEL], 2 [ON] (the HUI *mute*: its LED is the **inverse** of [ON]), 3 [SOLO], 5 V-pot press, 7 rec |
| `08` | 1 SHIFT/ADD, 2 EDIT MODE, 3 UNDO, 4 ALT/FINE, 5 OPTION/ALL, 6 EDIT TOOL, 7 SAVE |
| `09` | 0 MIX/EDIT, 2 TRANSPORT, 3 MEM-LOC, 4 STATUS, 5 [EFFECT] |
| `0A` | Channel / bank left / right |
| `0B` | 2 PAN, 7–3 AUX1–AUX5 |
| `0C` | 1 AUX6, 2 AUTO SUSPEND, 3 FADER/AUX (flip), 6 REC/RDY ALL |
| `0D` | 5 SCRUB, 6 SHUTTLE |
| `0E` / `0F` | Transport / RTZ, END, ONLINE, LOOP, QUICKPUNCH |
| `14` / `1B` | [INC] / 0 = [F1] = [METER], 7 = [DEC] |
| `17`–`19` | DAW AUTO … keys, MONITOR STATUS, CREATE GROUP, 19/5 = [PAIR/GROUP] |
| `1C` | Insert page: 0 INSERT, 1 ASSIGN, 2–5 SELECT (ENTER) 1–4, 6 BYPASS, 7 COMPARE |

Joystick port (channel 15, `JOY_CHANNEL`): `BE 02 xx` / `BE 03 yy` X / Y; `BE 00 n` / `BE 01 n` ROUTING key
`n` down / up, wired `ROUTE_N = (0,4,1,5,2,6,3,7)` for keys 1–8 and `ROUTE_DIRECT = 8`. LEDs use the same
messages. AUX7, AUX8, [ENTER], the arrow keys, [GRAB] and ROUTING [STEREO] send nothing.

**Desk quirks handled**: it lights / clears some LEDs itself on a press (`_schedule_resync` sends the right
state again shortly after); it ignores messages right after coming online (`STARTUP_RESEND`); some keys
arrive on both ports (`_dedupe`); motor moves echo back (fader echo handling in `strips.py`).

---

## 4. The tick (`DM1000HUI.update_display`)

Per instance, about every 100 ms:

- Ping / online state; on coming online `_send_all(reset=True)`.
- Unit 0: long presses (`_check_holds`), state saving (`_state_tick`), device polling, DAW / tap / metronome
  LEDs, the 2×40 every other tick, the counter, `_undo_tick`, and in the step editor `_step_check_clip`,
  `_page_follow_tick`, `_lane_poll_assign`.
- Every fader unit: fader echo housekeeping, [ON] flashing, meters; polling of rings / faders / LEDs in
  modes without listeners (device, custom, clip, step editor, launcher LEDs, menu rings).

**Everything sent goes through a cache** (`_send_led`, `_send_knob`, `_send_display`, `_send_main`,
`_send_fader`), so polling every tick only sends changes. Never send raw for state the cache tracks.

---

## 5. Input

`receive_midi` dispatches by CC to one method per control:

| Method | Control | Owners, first match wins |
|---|---|---|
| `_rx_fader` | Fader LSB | `_fader_param()` (volume, flip, step proxies) |
| `_rx_vpot` | V-pot | [SEL] held (fold) → browsing → INSERT's menu → [F1] menu → step editor → [ON] held (monitoring) → custom assign → patch → joystick learn → `_turn_knob` |
| `_rx_lcd_knob` | Knobs under the display | browsing → INSERT's menu → menu → step editor → `_turn_dev(_lcd_params()[k])` |
| `_rx_tab` | Tab Scroll | browsing → menu → step editor → launcher → clip → custom → `_move_lcd_group` |
| `_rx_ping`, `_rx_joy_port` | Ping, the joystick / ROUTING port | |

Switches go to `_switch(zone, port, down)`: strip zones to `_strip_key`; everything else through the key
tables built in `_key_tables()` (`(zone, port) → handler name`, or a whole zone → handler). A key given two
jobs raises at start-up. In the step editor `_step_allows` filters the keys (a closed mode).

Modifiers are held flags in `_SHARED`: `option` (OPTION_KEYS), `alt` (ALT_KEY), Delete / Duplicate
(`_edit_mod()`). Long presses store the press time; `_check_holds()` fires the long action while held.

**DAW keys**: `DAW_KEYS` in settings.py maps `(zone, port) → name`; `transport._daw_key(name)` flips
`DAW_SWITCHES[name]` (a song property), calls `DAW_CALLS[name]` (a song function), or runs `_daw_<name>`.

---

## 6. Modes and overlays

`_SHARED.mode`: `MODE_PAN` -1, sends 0–4, `MODE_DEVICE` 10, `MODE_INPUT/OUTPUT` 20/21, `MODE_CUSTOM` 30,
`MODE_CLIP` 40, `MODE_STEP` 50. `_set_mode()` switches and refreshes every instance. `_mode_param(t, s)` is
the parameter a strip controls; `_knob_param` / `_fader_param` apply flip and the overlays.

Overlays that take over input and display while active, in priority order:

| Overlay | State | Display | Input |
|---|---|---|---|
| Browsing | `_SHARED.browse` | `_browse_lines` | V-pots, knobs, Tab, push |
| INSERT's new-clip menu | `_SHARED.new_clip` | `_new_clip_lines` | V-pots, knobs, push |
| [F1] menu | `_SHARED.menu`, `menu_page` | `_menu_lines`, scribbles, cell 8, rings | V-pots, knobs, Tab, [INC]/[DEC], SELECT 1–4, push |
| Launcher (clip mode only) | `_SHARED.launcher`, `launch_scene` | `_launch_lines`, track scribbles, `Lnch` | [SEL]/[SOLO]/[ON], Tab |

**Proxies**: anything the shared fader / ring / 2×40 code shows can be a small object shaped like a Live
DeviceParameter (`name`, `value`, `min`, `max`, `is_quantized`, `str_for_value`): `ClipParam`,
`StepVelocity`, `StepLane`, `StepRing`, `StepCell` (also used for menu items). Return one from
`_fader_param` / `_knob_param` / `_lcd_params` and the rest just works.

### The [F1] menu (menu.py)

`MENU_GROUPS` = `(strip name, 2×40 name, step-editor-only, items)`. An item is a key in `MENU_ITEMS`
(handled in `_menu_turn` / `_menu_cell`), a field of `STEP_SETTINGS` (`step_*`, stored in the clip's name
tag), or a page tool (`pg_*`, pagetools.py). On/off items are listed in `MENU_SWITCHES` (SELECT flips them).
To add a setting: add the item to a group and `MENU_ITEMS`, a branch in `_menu_turn` and `_menu_cell`.

### The step editor

The clip is the only storage. A page is read into 16 step descriptions (`_step_read`: pitches, start, length,
velocity, roll chain, covered steps) cached ~50 ms; an edit builds the new notes for one step and replaces
exactly the notes it was read from (`_step_replace`). Undo: `_undo_touch(key)` opens one Live undo step per
gesture (same key = same step), closed after `UNDO_QUIET` or by another gesture. Settings live in the clip
name tag (`NAME_TAG`).

The editor has three views of one clip: notes (the default), the **drum view** (`_drum_on()`, drum.py: the focus
pad's pitch filters every note edit) and the **audio view** (`_audio_view()`, audio.py: `_step_clip()` also
returns audio clips). An audio clip has no notes, so `_step_read` gives empty steps and every edit is a lane
edit (steplock.py): the input (`_step_turn`, `_step_button`, `_step_layer_key`), the display (`_step_leds`,
`_step_scribble`, `_step_cell`, `_step_lines`), `_fader_param`, the menu groups and the page tools branch on
`_audio_view()` first. A lane is always on the faders there (`_audio_keep_lane`, called from
`_step_check_clip` every tick); step mute is the track Volume lane at its minimum, its earlier value kept in
`step_mem[("mute", step)]`. The V-pots play a second lane, or Nudge (`_SHARED.audio_pot` = a lane
number or "nudge"; warp.py): a step's marker is the one near its grid line, its nudge the distance
from it; markers are added on the grid lines (step and both neighbours) before one moves, cached in
`_SHARED.warp_cache`. [SOLO] is accent (the Volume lane above its base); V-pot push resets the V-pot lane
(`_audio_reset`), OPTION + push shows the details.

### Clip envelopes (steplock.py)

Called "clip envelopes" / `ENV n` on the desk; the code still says "lock" for a step with its own value.
A lane is one clip automation envelope. `_lane_read(k)` samples the envelope just after each step's grid line
(and just before its end, to see slides): the most common value is the base, others are locks.
`_lane_change(k, locks, slides, steps, key)` writes **only the changed steps** with `insert_step` (a slide
is `LANE_SLIDE` flat parts), plus the sliding step before one that changed. The first set step creates the
envelope (`create_automation_envelope`); the last lock gone clears it (`clear_envelope`). The parameter is chosen in a one-list browser (`_lane_pick_list` / `_lane_pick_turn` /
`_lane_pick_push`, state `_SHARED.lane_pick = {"dev", "i"}`): devices then Mixer, push to enter, `..` back.
Nothing is assigned automatically.
An envelope can exist with no set steps, so never treat `automation_envelope(p)` "not None" as
"automated": `_lane_has_locks` reads the steps (cached `LANE_HAS_LIFE`). Lanes per track: `_SHARED.lanes = [[track, [8 params]], ...]`, saved with
the Set (`_lanes_snapshot` / `_lanes_load`).

---

## 7. Saved in the Set (persist.py)

JSON in `song.set_data(STATE_KEY)`: device slots, custom banks, joystick pair, clip grid, lock lanes.
Devices are stored by position + name and found again on load; an ID (`STATE_ID_KEY`) tells a different Set.

---

## 8. Recipes

- **A function on a User Defined Key**: find its `(zone, port)` (set `DEBUG = True`, press it, read
  `unhandled zone=.. port=..` in the log); add it to `DAW_KEYS`; add a `DAW_SWITCHES` / `DAW_CALLS` line or a
  `_daw_<name>(self, song)` method; for an LED see `_send_daw_leds`.
- **A clip-mode setting**: add it to `CLIP_LAYOUT_AUDIO/MIDI`, handle it in `ClipParam`
  (`is_enabled`, `min`/`max`, `_get`/`_set`, `step`, `push`, `str_for_value`); press-only → `CLIP_BUTTONS`.
- **A menu setting**: see "The [F1] menu" above.
- **A new mode**: a `MODE_X` constant and name; `_mode_param`; branches in `_send_names_inner`,
  `_update_lcd_inner`, `_send_mode_leds`, the tick if it needs polling; what a V-pot push does.
- **A `_SHARED` field**: add it to `_SHARED_FIELDS`; Live objects → reset in `_forget_set`; saved →
  `_state_snapshot` / `_state_load`.

---

## 9. The test harness (Python 3, no Live or desk needed)

`harness/sim.py` fakes `Live` and `_Framework` (Song, tracks, mixer, parameters, a clock) and loads the three
real script folders as Live would. Each `harness/t*.py` test builds on it (often by `exec`-ing another test's
set-up), sends desk MIDI into the instances and prints what happens.

Run everything from the folder that holds `harness/`. `<folder>` is the folder holding the three script
folders (`DM1000HUI`, `DM1000HUI_2`, `DM1000HUI_3`), for example `scripts` after unzipping a build there.
`harness/golden/` holds the reviewed output of every test (`golden.sh save` after reviewing a change).

| Tool | Use |
|---|---|
| `python3 harness/tstep.py <folder>` | Run one test against a script folder (the one holding `DM1000HUI/`, `_2`, `_3`) |
| `python3 harness/sim.py <folder> idle\|busy\|audio` | MIDI traffic counts over 60 simulated seconds |
| `./regress.sh BASE NEW [lines]` | Run every test against two script folders and show the tests whose output differs |
| `harness/golden.sh save` / `check [folder]` | Store the reviewed output of every test / fail on any difference (the tests as assertions) |
| `python3 harness/undef.py <folder>/DM1000HUI` | pyflakes undefined names, with `import *` resolved (underscore names are not exported by `*`) |
| `python3 harness/py37.py <folder>/DM1000HUI` | Parses with Python 3.7 grammar: Live 12.0 runs scripts on Python 3.7, the harness on a newer Python |

The workflow for a change: edit; run `undef.py` and `py37.py`; `./regress.sh` against the last build and read every
difference; write a test for the new behaviour; `golden.sh save` once the output is right. The harness can't
catch the desk's own quirks or Live's real behaviour: always finish on the desk with `Log.txt`. The scripts are
bash: on Windows run them in WSL or Git Bash.

Pitfalls: `from x import *` skips `_names` (import them explicitly); text sent to the desk must be ASCII
(`_ascii` in surface.py).

---

## 10. Debugging

- `Log.txt` in Live's Preferences folder (Windows: `%APPDATA%\Ableton\Live 12.x.x\Preferences\`); the script's lines contain `DM1000HUI`; Python errors
  `RemoteScriptError`. Each start logs `DM1000HUI loaded: version …`.
- `DEBUG = True` (settings.py) logs every MIDI message in and out per instance.
- An exception during start-up stops that instance loading (the desk's strips go dead). Guard start-up code.
- Restart Live after installing a build (it caches `.pyc`).

---

## 11. Making a build

1. Bump `VERSION` in `settings.py`; `DEBUG = False`.
2. Run `undef.py`, `regress.sh` and `golden.sh check`. `mkbuild.sh 1.1` stamps `VERSION = "1.1"` and zips.
3. The zip holds `DM1000HUI`, `DM1000HUI_2`, `DM1000HUI_3` without `__pycache__` / `.pyc`.
