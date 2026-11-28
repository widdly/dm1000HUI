# DM1000HUI — User Manual (1.0)

Use a Yamaha DM1000 as a hands-on controller for Ableton Live 12: mix on the motor faders, play
devices from the encoders, shape and sequence clips, launch clips, browse, and run the transport,
without reaching for the mouse.

*Unofficial. Not a Yamaha or Ableton publication.*

---

## Contents

1. Setting up
2. The control surface at a glance
3. The display
4. Modifier keys
5. Mixing
6. Transport, scenes and editing (User Defined Keys)
7. The settings menu ([F1])
8. Pan and sends
9. Device mode
10. Browsing
11. Custom mode
12. Clip mode
13. The clip launcher
14. The step editor
15. Clip envelopes
16. Inputs and outputs
17. Joystick
18. Saved with your Set
19. Limits
20. Troubleshooting
21. Quick reference

---

## 1. Setting up

### Installing the script

The script needs Live 12.

1. Quit Live.
2. Copy the three folders `DM1000HUI`, `DM1000HUI_2` and `DM1000HUI_3` into the User Library's *Remote
   Scripts* folder, for example `Documents\Ableton\User Library\Remote Scripts\`. Create *Remote Scripts*
   if it isn't there. Scripts here survive Live updates. All three are needed. When you update, delete
   the three old folders first.
3. Start Live. `Log.txt` shows `DM1000HUI loaded: version 1.0` (the version you installed), then a
   line with the Live and Python versions.

### Setting up the DM1000

1. Connect the DM1000's TO HOST USB port and install the Yamaha USB-MIDI driver.
2. DISPLAY ACCESS [SETUP] → **MIDI/Host** page → SPECIAL FUNCTIONS: DAW PORT = USB, three ports in a
   row (for example 3–5).
3. LAYER [REMOTE 1] → TARGET = **ProTools**.

The DM1000 controls Live only while the Remote Layer is selected.

### Setting up Live

Settings → Link, Tempo & MIDI → Control Surfaces, each with Input and Output on
the DM1000 port shown:

| Control Surface | Port | Does |
|---|---|---|
| DM1000HUI   | first DM1000 port (e.g. *Yamaha DM1000-3*) | faders 1–8, display, master section |
| DM1000HUI_2 | next port (*DM1000-4*) | faders 9–16 |
| DM1000HUI_3 | next port (*DM1000-5*) | joystick and SELECTED CHANNEL ROUTING buttons |

Sync isn't needed on these ports. After a few seconds the faders move to Live's levels.

### Suggested User Defined Keys

Most Live functions are DAW functions on the 12 USER DEFINED KEYS (see section 6 for the full list).
A layout for bank A that covers the script's own keys:

| Key | DAW function | In Live |
|---|---|---|
| 1 | DAW EDIT TOOL | Returns and master pinned to the right-hand faders |
| 2 | DAW AUTO SEND MUTE | Custom mode (hold: assign) |
| 3 | DAW AUTO PAN | Track inputs |
| 4 | DAW AUTO PLUGIN | Track outputs |
| 5 | DAW AUTO SUSPEND | Delete (hold with a target) |
| 6 | DAW MONITOR STATUS | Duplicate (hold with a target) |
| 7 | DAW SAVE | Next scene (OPTION: previous) |
| 8 | DAW AUTO TOUCH | Launch the selected scene |
| 9 | DAW OPTION/ALL | OPTION modifier |
| 10 | DAW ALT/FINE | ALT modifier (fine steps) |
| 11 | DAW SCRUB | Parameter wheel scrubs |
| 12 | UDEF BANK E | Switch to the transport bank |

Banks E and F hold the transport and track-window functions from the factory.

---

## 2. The control surface at a glance

| Section | In Live |
|---|---|
| Channel strips | Volume; the encoder mode's parameter; [SEL] select; [SOLO]; [ON] mute; encoder press = record-ready |
| ENCODER MODE [PAN], AUX SELECT [AUX1]–[AUX5] | Pan, sends A–E on the encoders |
| AUX SELECT [AUX6] | Clip mode → step editor → back (OPTION + [AUX6]: clip launcher) |
| FADER MODE [FADER/AUX] | Flip faders and encoders |
| DISPLAY ACCESS [PAIR/GROUP] | OPTION modifier |
| DISPLAY ACCESS [EFFECT] | Into / out of racks (hold: browse to replace the device) |
| [F1] (= [METER]) | Settings menu (OPTION + [F1]: joystick assign) |
| Display, Tab Scroll [◄]/[►] | Song position, names, meters, four parameters; move by four / page / bank |
| The 4 knobs below the display, their SELECT (ENTER) keys | The four parameters shown |
| INSERT / ASSIGN / COMPARE / BYPASS | Browsing, new clips, device on/off |
| Data Entry [INC] / [DEC] | Devices, clip slots, step editor layers, menu groups |
| Parameter wheel | Scrub / shuttle (when SCRUB / SHUTTLE is lit) |
| SELECTED CHANNEL ROUTING [1]–[8], [DIRECT] | Device slots; in the step editor: envelope lanes |
| Joystick | Two parameters as an X/Y pad |
| USER DEFINED KEYS | Transport and Live functions |

---

## 3. The display

Press DISPLAY ACCESS [REMOTE] for the Remote page; [F2] / [F3] / [F4] choose the Insert, Channel and
Meter views.

- **COUNTER**: song position in bars.beats.sixteenths.
- **SELECT ASSIGN**: what the encoders do: `Pan`, `SndA`–`SndE`, `Dv 1`… (device page), `Cst1`…
  (custom bank), `Asg1`… (custom assign), `Clip`, `Lnch` (launcher), the step editor's layer (`Note`,
  `Len`, `Roll`, `Dly`, `Vel`; `Env3` while envelope lane 3 is on the faders, `Asg3` while choosing its
  parameter), `In 1`/`In 2`/`Out1`/`Out2`, `Brws` while browsing, or the settings
  menu's group (`TIME`, `LNCH`, `REC`, `NOTE`, `STEP`, `PAGE`) while the menu is open.
- **Insert view (2×40)**: four values over the four knobs, names on top, values below. The bottom-right
  corner alternates between the end of the 4th value and the position of the four shown (`3/7`).
  Messages appear here for about 2 seconds.
- **Channel / Meter views**: 4-character names per strip (`1 Analog` → `1Anl`). In modes where the
  encoders don't control tracks, the names show what each encoder does.

---

## 4. Modifier keys

There are two modifiers, plus Delete and Duplicate.

| Modifier | Keys | Main uses |
|---|---|---|
| **OPTION** | DISPLAY ACCESS [PAIR/GROUP] or DAW OPTION/ALL (held) | Encoder press = default; [SEL] = fader to 0 dB; [ON]/[SOLO] = all tracks; [INC]/[DEC] in a rack = chain; step editor: every step / glide / next clip; launcher: scene; menu: fine tempo; [F1]: joystick assign; [AUX6]: launcher |
| **ALT** | DAW ALT/FINE (held) | Fine steps on encoders and knobs; [INC]/[DEC] = last / first device; clip mode [INC]/[DEC] = next clip, skipping empty slots; INSERT's clip menu = beats; launcher = select only |
| **Delete** | DAW AUTO SUSPEND (held) | + [SEL] / [EFFECT] / ROUTING slot / encoder press / DAW SAVE: delete |
| **Duplicate** | DAW MONITOR STATUS (held) | + the same: duplicate |

---

## 5. Mixing

### Faders

Each fader sets its track's volume; the DM1000's printed scale matches Live (0 on the fader = 0 dB; the
top = +6 dB). Faders without a track go to the bottom. **OPTION + [SEL]**: fader to 0 dB.

### [SEL], [ON], [SOLO], record-ready

| Control | Action |
|---|---|
| [SEL] | Select the track (one track: a script can't multi-select). On the selected track again: Live's bottom view switches between clip and devices |
| [SEL] held + its encoder | Fold (anticlockwise) / unfold a group track |
| [SEL] held + [ON] | Stop that track's clips |
| [ON] | Mute / unmute. Lit while the track plays, dark when muted, flashing while record-ready |
| [SOLO] | Solo |
| OPTION + [ON] / [SOLO] | Every track |
| Encoder press | Record-ready on / off (pan, send, device and custom modes) |
| [ON] held + encoder | Monitoring In / Auto / Off (the track isn't muted when you let go) |

### The 16-track window

The faders show 16 tracks at a time, marked in Live by a red box: your tracks, then the returns, then the
master. DAW BANK −/+ moves it 8 tracks, CHANNEL −/+ one track. Selecting a track outside the window
moves the window to it. **DAW EDIT TOOL** pins the returns and master to the right-hand faders while
the window moves over your tracks (press again to unpin).

### Flip

FADER MODE [FADER/AUX]: the faders take what the encoders control in the current mode, and the
encoders take volume. A fader on an on/off setting turns it on past halfway; on a list it steps through
it. In clip mode, touching the fader of a press-only setting (Launch, Duplicate …) presses it.

---

## 6. Transport, scenes and editing (User Defined Keys)

| DAW function | In Live | Light |
|---|---|---|
| PLAY | Play from the current position; again: stop. Hold 1 s: stop and go to the start | As in Live |
| STOP / REC | Stop / Arrangement record | As in Live |
| REW / FF | Move back / forward; hold to keep moving | |
| RTZ / END | To the start / end | |
| LOOP / IN / OUT / AUDITION | Loop on/off / loop start = playhead / loop end = playhead / to loop start | LOOP lit |
| SCRUB / SHUTTLE | The Parameter wheel moves the playhead (press again, or a transport key, to stop) | Lit while on |
| ONLINE | Metronome | Flashes with the beat |
| SUSPEND GROUP | Tap tempo | Flashes on the beat |
| QUICKPUNCH / PRE / POST | Arrangement overdub / punch-in / punch-out | Lit while on |
| AUTO FADER / AUTO WRITE | Session automation arm / Session record | Lit while on |
| AUTO READ | Re-enable automation | |
| AUTO TOUCH / LATCH / OFF | Launch selected scene / capture and insert scene / stop all clips | |
| AUTO TRIM | Back to Arrangement | Lit when needed |
| AUTO MUTE / AUTO SEND | Unmute all / unsolo all | |
| AUTO STATUS | Selected track's monitoring In / Auto / Off | |
| AUTO SUSPEND / MONITOR STATUS | Delete / Duplicate (hold with a target) | |
| SAVE | Next scene (OPTION: previous); the display shows its name | |
| AUTO SEND MUTE | Custom mode (hold: assign) | Lit / flashing |
| AUTO PAN / AUTO PLUGIN | Track inputs / outputs | Lit / flashing |
| EDIT TOOL | Pin returns and master to the right | Lit while pinned |
| REC/RDY ALL | Arm all tracks, or disarm all if any is armed | |
| CREATE GROUP | Capture MIDI | |
| WIN MIX/EDIT | Session ↔ Arrangement | |
| WIN MEM-LOC / STATUS / TRANSPORT | Add or delete a locator / next / previous locator | |
| EDIT MODE | Show / hide the browser | |
| UNDO / SHIFT/ADD | Undo / redo | |
| BANK −/+, CHANNEL −/+ | Move the track window | |
| OPTION/ALL, ALT/FINE | Modifiers (section 4) | |

### Delete and Duplicate

Hold the Delete or Duplicate key and press a target. Everything can be undone with Ctrl+Z in Live.

| Target | Delete | Duplicate |
|---|---|---|
| [SEL] | The track | The track |
| [EFFECT] or a ROUTING slot | The device | — (not possible from a script) |
| DAW SAVE | The selected scene | The selected scene |
| Encoder press, clip mode | The clip | The clip, into the slot below |
| Encoder press, device / custom mode | That parameter's automation in the track's playing clip | — |

---

## 7. The settings menu ([F1])

[F1] (or DISPLAY ACCESS [METER], which sends the same) opens one menu in every mode. It takes over the
2×40, the scribble strips, SELECT ASSIGN, the encoders and the four knobs until you close it; faders,
[SEL]/[ON]/[SOLO] and transport keep working underneath.

| Control | In the menu |
|---|---|
| Knobs 1–4 | Change the four settings shown |
| SELECT keys under the knobs | Flip an on/off setting; run a page tool |
| Encoders 1–16 | 16 settings at a time: four groups of four, like device parameters. Turning one jumps the 2×40 to its group |
| [INC] / [DEC], Tab Scroll | Next / previous group |
| OPTION (or ALT) + turn | Fine steps (tempo 0.1 BPM, groove and swing 1 %) |
| [F1] again, or an encoder press | Close |

Reopening shows the group you were last on (the step editor and the other modes each remember
their own).

| Group | Settings |
|---|---|
| **TIME** | Tempo · Groove (Live's global groove amount, 0–131 %) · Swing · Metronome |
| **LAUNCH** | Launch Q (Live's global launch quantization) · New clip (length used by INSERT's clip menu; ALT held = beats) · Play new (a new clip from INSERT's menu starts playing) |
| **RECORD** | Rec Quant (MIDI record quantization) · Overdub (arrangement overdub) · Auto Arm (session automation arm) |
| **NOTES** *(step editor)* | Key · Scale · Lock (scale lock) · Def vel; SELECT under Key / Scale: Key from Live |
| **STEPS** *(step editor)* | Grid · New len (length of new steps) · Follow (page follows the playhead) |
| **PAGE** *(step editor)* | Copy page · Rotate · Octave · Clear page (section 14) |

In the step editor the order is NOTES, STEPS, PAGE, then TIME, LAUNCH, RECORD.
**OPTION + [F1]** is the joystick assign (section 17); plain [F1] also cancels an assign in progress.

---

## 8. Pan and sends

| Control | Action |
|---|---|
| ENCODER MODE [PAN] | Encoders set pan (`Pan`) |
| AUX SELECT [AUX1]–[AUX5] | Encoders set send A–E (`SndA`–`SndE`) |
| Encoder press | Record-ready |
| OPTION + encoder press | Default: pan centre, send off |
| Flip | Faders set pan / the send; encoders set volume |

The Insert view keeps showing the selected device's four parameters, so the knobs still play it.

---

## 9. Device mode

The 16 encoders play one device or plug-in; Live marks it with the blue hand.

1. Press ROUTING [DIRECT] for the device selected in Live, or a ROUTING [1]–[8] slot holding a device.
2. Press [PAN] or an [AUX] key to go back to mixing.

### Pages

Each page holds 16 parameters, in Live's standard banks of eight (two banks per page); racks show their
macros. SELECT ASSIGN shows `Dv 1`, `Dv 2`…; changing device or page shows its name for a moment.

| Control | Action |
|---|---|
| Encoder turn | Small steps; switches and lists one step per click (ALT: fine) |
| Encoder press | Record-ready. OPTION + press: the parameter's default |
| Knobs 1–4 | The four parameters shown (turning an encoder moves the view to its four) |
| SELECT keys under the knobs | A switch steps to its next value; anything else returns to its default |
| Tab Scroll [◄]/[►] | Previous / next four; past the end, the previous / next device |
| BYPASS | Device on / off |
| Flip | The faders play the 16 parameters |

### Device slots: ROUTING [1]–[8]

| Action | Result |
|---|---|
| Select a device in Live, press an empty slot | The device is locked to that slot |
| Press a flashing slot | Control that slot's device |
| Hold a slot 1 s | Clear it |
| [DIRECT] | Follow the device selected in Live again |

Lit = device mode on this slot's device; flashing = a slot holding a device; [DIRECT] lit = following
Live's selection.

### Moving between devices

| Control | Action |
|---|---|
| [INC] / [DEC] | Next / previous device on the track |
| ALT + [INC] / [DEC] | Last / first device |
| [EFFECT] | On a rack: into its first chain; inside a rack: back out |
| OPTION + [INC] / [DEC] | Inside a rack: next / previous chain |
| [EFFECT] held | Browse to replace the device |

### Live's "Lock to Control Surface"

If you lock the DM1000 to a device in Live, keys that would move off it ([INC], [DEC], Tab Scroll,
[DIRECT]) first show `Locked to <device> in Live` and do nothing. Press the same key again within
2 seconds to unlock and do its job.

Frozen tracks can't be edited: the display says so and the encoders leave them alone.

---

## 10. Browsing

| Key | Device mode | Clip mode |
|---|---|---|
| ASSIGN (or [EFFECT] held) | Find a preset or device to replace the device | Find a sample or clip for the selected slot |
| COMPARE | Try presets: each loads as you stop on it | Try samples in the slot as you stop on them |
| INSERT | Add a device after the device | Audio track: a sample into the first empty slot below. MIDI track, empty slot: the new-clip menu (section 12) |

| While browsing | Action |
|---|---|
| Turn any encoder or knob | Move through the list (entries ending in `>` are folders) |
| Encoder press or Tab [►] | Open a folder, or load the entry and finish |
| Tab [◄] | Back up one level |
| [EFFECT] or the same key again | Finish without loading |

ASSIGN and COMPARE open the list at what you have now. On a track with no devices they add one.
On a MIDI track in clip mode only Live's Clips category is listed.

---

## 11. Custom mode

Your own layout: each encoder plays a parameter you choose, from any device on any track, in 8 banks of 16.
The custom key is DAW AUTO SEND MUTE.

| Control | Action |
|---|---|
| Custom key | Custom mode (`Cst1`…) |
| Custom key held 1 s | Assign mode (`Asg1`…); [SEL] lit on assigned encoders |
| In assign mode: turn an encoder | Pick it; turn again to choose a parameter of the blue-hand device |
| In assign mode: encoder press | Assign it |
| In assign mode: [SEL] | Clear that encoder |
| Tab Scroll | Previous / next bank |
| Knobs 1–4 | The group of four holding the last encoder turned |
| OPTION + encoder press | The parameter's default |

---

## 12. Clip mode

[AUX6] enters clip mode: the encoders shape the clip in Live's Clip View; SELECT ASSIGN shows `Clip`.
[AUX6] again goes into the step editor on a MIDI clip, or its audio view on an audio clip (section 14), or
back to the previous mode.

### Choosing the clip

| Control | Action |
|---|---|
| Click a clip in Live | The desk follows |
| [SEL] | Choose the track |
| [INC] / [DEC] | Down / up the track's slots, empty ones included |
| ALT + [INC] / [DEC] | Next / previous clip, skipping empty slots |

### Audio clips (groups of four, Tab Scroll moves between them)

| Group | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Sound | Gain | Transpose | Detune | Warp mode |
| Loop | Loop on/off | Position | Length | Start |
| Clip | End | Colour | Launch [Play] | Clear Env |
| Edit | RAM | Crop | Clip on/off | Dup Clip |

### MIDI clips

| Group | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Notes | Transpose | Velocity | Dynamics | Note Len |
| Timing | Quantize [grid] | Strength | Swing | Nudge |
| Loop | Loop on/off | Position | Length | Start |
| Clip | End | Colour | Launch [Play] | Duplicate (doubles the loop) |

Settings in [brackets] act when you press the encoder. The note tools change every note as you turn; each
gesture is one undo step.

### Insert-view keys

| Key | Action |
|---|---|
| BYPASS | Clip on / off (lit while off) |
| ASSIGN / COMPARE | Browse for a sample or clip for the slot |
| INSERT on an audio track | A sample into the first empty slot below |
| INSERT on a MIDI track's empty slot | The **new-clip menu**: turn for 1–16 bars (ALT: beats); push to create it. With *Play new* on (the default) it starts on the next launch-quantize boundary; OPTION + push does the opposite. INSERT again cancels |

### Entering the step editor

[AUX6] in clip mode on a MIDI clip opens the step editor (on an audio clip: its audio view, section 14). On
an empty slot of a MIDI track it first opens the new-clip menu, then goes straight into the editor on the new
clip.

---

## 13. The clip launcher

**OPTION + [AUX6]** (from any mode except the step editor) shows clip mode's launcher view; OPTION + [AUX6]
again goes back to the clip settings. SELECT ASSIGN shows `Lnch`; the scribbles show track names.

The [SEL], [SOLO] and [ON] keys of the 16 strips are a grid of clip slots: [SEL] = the first scene shown,
[SOLO] = the second, [ON] = the third; one column per track on the faders.

| Control | Action |
|---|---|
| Press a slot with a clip | Launch it (Live's global launch quantization) and select it: its clip goes on the encoders |
| Press an empty slot | Stop that track, or, if the track is armed, record a new clip there |
| ALT + slot | Select only |
| OPTION + slot | Launch that slot's whole scene |
| Tab Scroll | Scene window up / down one scene |
| CHANNEL / BANK | Track window, as usual |
| Encoders, knobs, encoder press | The selected clip's settings (as in clip mode) |
| Faders | Track volumes |

| LED | Means |
|---|---|
| Steady | A clip |
| Slow blink | Playing |
| Fast blink | Queued to start, or recording |
| Dark | Empty |

Live's red box covers the 16 tracks × the 3 scenes shown and moves with Tab. The 2×40 shows
`LAUNCH scenes 2-4 of 12` and the selected slot (`Bass 3: Riff play`). Leaving clip mode
turns the launcher off.

---

## 14. The step editor

A 16-step sequencer on the MIDI clip in Live's Clip View (MIDIbox SEQ style). Strip *n* is step *n* of the
page. Enter it with [AUX6] from clip mode; **[AUX6] is the only key that leaves it** (the transport, the
modifiers, Delete / Duplicate, undo, [INC]/[DEC], [F1], CHANNEL −/+ and most DAW keys still work inside).

When it opens on a clip, it reads the clip's grid and guesses the key and scale from the notes, unless the
clip carries settings saved by the editor (they are stored at the end of the clip's name, like
`Lead [C|Minor|1/16|L|1]`, with `|V90` when the default velocity isn't 100; rename the clip freely, the tag
is kept). With Live's **Scale Mode** on, a clip without the tag opens on Live's key and scale instead of the
guess (the 2×40 says `Live's G Mixolyd`).

### The strips

| Control | Action |
|---|---|
| Fader | Step velocity. Moving the fader of an empty step switches it on |
| [SEL] | Step on / off (an off step remembers its note for this session) |
| Encoder | The current **layer** of that step |
| OPTION + encoder | The layer on every step of the page |
| [INC] / [DEC] | Next / previous layer: Note, Length, Roll, Delay, Velocity, Chance |
| [SOLO] held + encoder | Chord on that step (diatonic chords when scale lock is on); a plain [SOLO] press: back to one note |
| [ON] held + encoder | That step's length |
| OPTION + [ON] | Glide (the note lasts to the next note); with an envelope lane selected: slide (section 15) |
| Encoder press | Show the step's details on the 2×40 (press again to hide) |
| Knobs 1–4 | The group of four steps shown |

Layers: **Note** (pitch; with scale lock on it moves through the scale, ALT = a semitone), **Length**,
**Roll** (repeats at 1/2 … 1/8 of a step, flat, rising or falling), **Delay** (the note's offset in the
step, 5 % a click, ALT 1 %), **Velocity**, **Chance** (Live's note probability: how often the step plays,
5 % a click, ALT 1 %; a chord or roll gets one value for all its notes). New steps get the NOTES group's
**Default velocity**.

### Pages, tracks and clips

| Control | Action |
|---|---|
| Tab Scroll | Previous / next page of 16. On the last page, Tab [►] twice adds 16 steps to the clip |
| CHANNEL −/+ | Previous / next MIDI track (same scene) |
| OPTION + [INC] / [DEC] | Next / previous clip on the track |
| INSERT on an empty slot | New-clip menu |

### Display and lights

- 2×40: the four steps over the knobs (position `1.2.1`, value, `>` on the step playing), the group of four in
  the corner.
- [SEL] lit = step on; [SOLO] lit = chord; [ON] lit = step set on the selected envelope lane (OPTION held: glide or
  slide).
- **Meter chaser**: the meter of the step playing shows its velocity (or the lane's value), never below two
  segments so an empty step still shows.

### Settings ([F1] → NOTES, STEPS, PAGE)

- **Key / Scale / Lock / Def vel**: scales Pent Maj, Pent Min, Major, Minor, Harm Min, Mel Min, Dorian,
  Phrygian, Lydian, Mixolyd, Locrian, Chromatic. Switching Lock on snaps the clip to the scale at once,
  following music theory (in C minor, C# = ♭2 → D; F# = ♭5 → G). Lock is off by default. **Def vel** is the
  velocity of new steps (1–127, stored in the clip's tag).
- **Key from Live**: SELECT under Key or Scale copies Live's key and scale (Live 12's Scale settings). A
  scale the editor doesn't have (Whole Tone, blues …) says `not in the list`.
- **Grid** (1/32 … 1/4, triplets), **New len** (length of new steps), **Follow** (the page follows the
  playhead while the clip plays).
- **PAGE tools** (each one undo step):

| Tool | How | Does |
|---|---|---|
| Copy page | SELECT under knob 1 | The page's notes and envelope steps onto the next page (adds a page at the end) |
| Rotate | Turn knob 2 | The page's notes and envelope steps one step later / earlier, wrapping round |
| Octave | Turn knob 3 | The page's notes up / down 12 |
| Clear page | SELECT under knob 4 | Removes the page's notes (envelope steps stay) |

### Drum view (Drum Rack tracks)

On a clip whose track has a **Drum Rack**, the step editor opens as a drum matrix. [SEL], [SOLO] and [ON] of
the 16 strips are **3 pads × 16 steps**: [SEL] = the lowest pad of the window, [SOLO] the next, [ON] the next.
Only the rack's pads that hold something are listed, lowest note first.

| Control | Action |
|---|---|
| Matrix key | Add / remove that pad's hit on that step (lit = a hit), and make its row the **focus row** |
| ALT + matrix key | Focus that row without changing the hit |
| Fader | Velocity of the focus row's hit on that step; moving it on an empty step adds a hit |
| Encoder | The layer for the focus row's hit: Length, Roll, Delay, Velocity, Chance (no Note layer) |
| OPTION + encoder | The layer on every hit of the focus row on the page |
| [INC] / [DEC] | Next / previous layer |
| OPTION + Tab Scroll | Move the pad window one pad |
| Tab Scroll | Page |
| Rec LEDs | Show the step playing |
| OPTION + matrix key | Mute / unmute that pad's chain in the Drum Rack (`M` on the 2×40) |
| OPTION + ALT + matrix key | Solo / unsolo that pad (`S`) |
| Rec key | Show that step's details on the 2×40 (again: hide) |
| Rec held + another Rec key | Copy every pad's hits from the held step to the other one (one undo step) |
| OPTION + Rec key | With an envelope lane on the faders: slide (OPTION + [ON] is pad mute here) |
| ROUTING / [DIRECT] | Envelope lanes, as on any clip. The assign list starts with the focus pad's own devices (`Kick 808: Simpler`), so a lane can belong to one drum |

Page tools work on every pad (Octave isn't offered). 2×40: the top line shows the three pads of the window (`*` = focus row); the bottom line shows the focus row's
four steps over the knobs, in the current layer. SELECT ASSIGN shows the focus pad (`Kick`). [SOLO] chords and
OPTION + [ON] glide aren't available in the drum view (those keys are matrix rows).

**[F1] → DRUM** (the drum view only) writes patterns into the focus row, on the page shown:

| Knob | Setting |
|---|---|
| 1 Hits | How many hits over the 16 steps (0–16), spread as evenly as possible (euclidean) |
| 2 Rotate | Shift the pattern by steps |
| SELECT 3 Write row | Replace the focus pad's hits on this page with the pattern (Default velocity, New len length; one undo step) |
| SELECT 4 Clear row | Remove the focus pad's hits on this page |

**[F1] → STEPS → Drum** switches the drum view off (or on) for this clip; the choice is stored in the clip's
name tag. In the drum view the NOTES group holds only Def vel (pads have fixed notes).

### Audio view (audio clips)

On an audio clip, [AUX6] from clip mode opens the step editor's audio view. A step is one slot of the grid
(1/16 by default: 16 steps = one bar = one page). Everything a step does is written as the clip's own
envelopes (section 15), so the audio itself is never changed. The clip should be warped; if it isn't, the
display says so.

**Lanes:** two envelope lanes are at hand on every step: one on the **faders** and a second on the **V-pots**.
The faders start on the track's **Volume**, the V-pots on **Pan**. On a track with no lanes, opening an audio
clip puts Volume, Pan and Send A on ROUTING [1]–[3]. A ROUTING key puts its lane on the faders; pressing it
again (or [DIRECT]) brings Volume back. **[INC] / [DEC]** put the next / previous other lane on the V-pots;
after the lanes comes **Nudge** (below).

**Nudge** moves the clip's warp markers, so the audio's timing changes (the clip must be warped):

- Turning a step's V-pot moves the hit at the start of the step earlier or later: 1/64 beat a click (ALT:
  1/256), up to 48 % of a step either way (±60 ms at 120 bpm on 1/16; use a coarser grid for more). The
  scribble shows it in ms (`+16`, `-8ms`, `0ms`).
- Markers are added where needed: on the step's grid line, and on the steps either side to hold the rest of
  the clip in place. Adding one changes nothing you can hear. They show in Live's Clip View.
- **OPTION + V-pot** moves every step of the page at the same place in the beat: V-pot 2 (or 4) for swing,
  each V-pot in turn for a drag or push feel.
- **V-pot push** puts that step's marker back on the grid line. One undo step per gesture.

| Control | Action |
|---|---|
| Fader | The fader lane's value on that step; moving it sets the step |
| V-pot | The V-pot lane's value on that step (2 % of the range a click; ALT: 0.4 %) |
| [SEL] | Step mute: the Volume envelope goes to silence on that step ([SEL] lit = plays). Again: the step plays as before (a Volume value it had comes back) |
| [ON] | Clear the step on the fader lane ([ON] lit = set) |
| OPTION + [ON] | Slide towards the next step's value (again: flat) |
| OPTION + fader / V-pot | Move every set step on the page together, on that lane |
| [SOLO] | Accent: the step's Volume about 3 dB above the rest ([SOLO] lit = accented). Again: back as it was |
| [INC] / [DEC] | Another lane on the V-pots, then Nudge |
| V-pot push | That step back to the V-pot lane's base (Nudge: back on the grid) |
| OPTION + V-pot push | Both lanes' values on that step (`5: 1.2.1 Volume -5.8dB* Pan 24L`; `*` set, `~` slides) |
| Tab / CHANNEL −/+ | Page / previous or next audio track |
| Rec | No job in the audio view |

The scribble strips and rings show the V-pot lane (`24L`, `C`; `mute` on a muted step); the faders show their
lane by their position, and the 2×40 shows its values (`-5.8dB*`, `*` = set on this step). The playhead meter
shows the fader lane's value on the step playing. The 2×40's top line, with a step shown, names both lanes
(`AUDIO 1-16/32 F:Volume V:Pan 1/16`).

**[F1]:** STEPS (Grid, Follow), PAGE (Copy page, Rotate and Clear page act on the envelope steps of every lane),
then the usual groups. NOTES, DRUM, New len and Octave aren't shown.

**Good to know:** the Volume lane is clip automation, so while the clip plays it overrides the track fader.
Hold ROUTING [1] to remove the lane and its envelope in this clip (the Volume lane then comes back, empty).

---

## 15. Clip envelopes

In the step editor you can give each step its own value for a device or mixer parameter (filter cutoff,
decay, a send): the sound changes on that step and returns after it. The values are written as the clip's own
envelopes (Live's Clip View → Envelopes), so they play, save and copy with the clip. A step with its own value
is a **set** step; the others follow the envelope's **base** value.

### Envelope lanes: ROUTING [1]–[8]

In the step editor the ROUTING buttons are 8 **envelope lanes** (`ENV 1`–`ENV 8`), each holding one
parameter of the clip's track. Lanes belong to the track and are saved with the Set.

| Control | Action |
|---|---|
| Empty ROUTING key | Choose its parameter (LED flashes fast; SELECT ASSIGN shows `Asg3`) |
| ROUTING key of a lane | The faders edit that envelope (again: velocity back on the faders) |
| ROUTING held 1 s | Delete that envelope from this clip and unassign the lane (Ctrl+Z in Live undoes the delete; other clips keep theirs) |
| OPTION + ROUTING | Clear the whole page on that envelope |
| [DIRECT] | List the 8 lanes on the 2×40 (`*` = has set steps here) and put velocity back on the faders |

### Choosing the parameter

The 2×40 shows one list, browser style (`Auto Filter >  [Mixer >]  …`):

| Control | Action |
|---|---|
| Turn any encoder or knob | Move through the list |
| Push an encoder on a device (`>`) | Its parameters, with `..` at the top |
| Push on `..` | Back to the devices |
| Push on a parameter (or the flashing ROUTING key) | Take it: the lane goes steady and onto the faders |
| The flashing ROUTING key on a device or `..` | Cancel |
| Click (or move) a control of this track in Live | Take it at once (only while the ROUTING key flashes) |

The list holds the track's devices, then **Mixer** (Track Volume, Track Panning, the sends). Only this track's
parameters can be used: a clip's envelopes can't reach other tracks.

LEDs: lit = the lane on the faders; blinking = a lane with set steps in this clip; fast blinking = choosing its
parameter; [DIRECT] lit while a lane is on the faders.

### Editing an envelope (a lane on the faders)

SELECT ASSIGN shows `Env3`. The 2×40 shows the four steps as in note editing, with the envelope's value in
place of the velocity: `A2 2.4k*` (`*` = set on this step) or `-- 1.2k` (no note, base value).

| Control | Action |
|---|---|
| Fader | That step's value; moving it sets the step. The 2×40 jumps to that fader's group of four |
| [ON] (press and release) | Clear the step back to the base ([ON] lit = set) |
| OPTION + [ON] | Slide: the step glides towards the next step's value (as a staircase of 4), again: flat |
| OPTION + fader | Move every set step on the page together |
| Encoders, [SOLO], [SEL], [INC]/[DEC], Tab | Unchanged: the note layers keep working |

Each edit writes only the steps it changes, so anything you drew in Live elsewhere in the envelope stays. Steps
without notes can be set too. The meter chaser follows the envelope's value. Live creates the envelope the first
time you set a step. Clearing the last set step removes
the envelope, so the parameter is free to move by hand again.

---

## 16. Inputs and outputs

DAW AUTO PAN (inputs) / AUTO PLUGIN (outputs): the encoders choose each track's routing.

| Press | Result |
|---|---|
| First | Encoders choose the type (`In 1` / `Out1`); key lit |
| Second | Encoders choose the channel (`In 2`); key flashes. If Live greys this menu out, this press finishes |
| Third | Back to the previous mode |

Encoder press = the key again. OPTION + turn changes the other menu.

---

## 17. Joystick

The joystick plays two parameters: left/right one, forward/back the other.

1. **OPTION + [F1]**, then turn two controls (encoders in device or custom mode, or the knobs): the first
   becomes X, the second Y. They are only picked, not changed. [F1] cancels.
2. The pair stays on the joystick wherever you work. OPTION + [F1] releases it; again assigns a new pair.

---

## 18. Saved with your Set

Stored in the Live Set and restored when you open it: device slots (ROUTING 1–8), all custom banks and the
current bank, the joystick pair, clip mode's Quantize grid, and the envelope lanes of each track. The step
editor's key, scale, grid, lock and new-step length are stored in each clip's name.

Not saved (back to defaults when Live restarts): *Play new*, *New clip* length, *Follow*.

---

## 19. Limits

Not on the desk yet, but planned now that the script is Live 12 only: clip launch settings (mode,
quantization, legato, velocity), Chance, groove per clip, warp-marker nudge, Live 12's scale.

What Live doesn't let a script do:

- MIDI CC / modulation wheel envelopes in clips can't be read or written by scripts.
- Devices can be deleted but not duplicated.
- Only Session clips can be chosen from the desk; the step editor and launcher work on Session clips.
- A script can't select several tracks: [SEL] selects one track.
- Plug-in windows can't be opened from a script.
- The DM1000's arrow keys, [GRAB], ROUTING [STEREO], AUX SELECT [AUX7]/[AUX8] and [ENTER] send
  nothing to the computer in the Remote Layer.

---

## 20. Troubleshooting

| Problem | Check |
|---|---|
| Nothing responds | Remote Layer selected with TARGET ProTools? Three Control Surfaces on three DM1000 ports in a row, in order? |
| DM1000HUI missing from Live's Control Surface list | The three folders sit directly in *Remote Scripts* / *MIDI Remote Scripts* (not inside another folder)? Restart Live after copying |
| Faders or names wrong just after starting | Wait a few seconds: the desk is updated again after it comes online |
| A User Defined Key does nothing | Its DAW function on the User Def page (section 6) |
| Joystick or ROUTING keys do nothing | The DM1000HUI_3 Control Surface in Live |
| Meters show a fixed dot pattern | Switch the DM1000 off and on |
| Blue hand doesn't follow Live | A slot is in use: press ROUTING [DIRECT] |
| Keys show "Locked to … in Live" | Press the same key again within 2 s to unlock |
| Keys do nothing in the step editor | It's a closed mode: [AUX6] leaves it |

For a bug report, set `DEBUG = True` in `DM1000HUI/settings.py`, reproduce the problem and send Live's
`Log.txt` (on Windows: `%APPDATA%\Ableton\Live 12.x.x\Preferences\`).
The log's first DM1000HUI line names the build.

---

## 21. Quick reference

| Where | Control | Action |
|---|---|---|
| Anywhere | [F1] / OPTION + [F1] | Settings menu / joystick assign |
| | OPTION + encoder press | Default |
| | OPTION + [SEL] | Fader to 0 dB |
| | OPTION + [ON] / [SOLO] | All tracks |
| | [SEL] held + encoder / + [ON] | Fold group / stop track's clips |
| | [ON] held + encoder | Monitoring |
| | ALT + turn | Fine |
| | [AUX6] / OPTION + [AUX6] | Clip mode → step editor → back / clip launcher |
| | DAW EDIT TOOL | Pin returns + master |
| Device | [INC]/[DEC] (ALT: last/first; OPTION: chain) | Devices |
| | [EFFECT] press / hold | Rack in/out / browse |
| | ROUTING 1–8 / [DIRECT] | Slots / follow Live |
| Clip | [INC]/[DEC] (ALT: skip empty) | Slots |
| | INSERT on empty MIDI slot | New-clip menu |
| Launcher | [SEL]/[SOLO]/[ON] | Scenes 1–3 of the window (ALT: select, OPTION: scene) |
| | Tab | Scenes |
| Step editor | Fader / [SEL] / encoder | Velocity / on-off / layer |
| | [INC]/[DEC], OPTION + [INC]/[DEC] | Layer, clip |
| | [SOLO] held + encoder / [ON] held + encoder | Chord / length |
| | OPTION + [ON] | Glide (lane: slide) |
| | Tab / CHANNEL −/+ | Page / track |
| | ROUTING / [DIRECT] | Envelope lanes / lane list |
| Menu | Knobs, encoders / SELECT / [INC][DEC], Tab | Change / flip, run / group |

