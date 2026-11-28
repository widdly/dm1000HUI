# DM1000HUI: an Ableton Live 12 remote script for the Yamaha DM1000

Use a **Yamaha DM1000** as a hands-on controller for **Ableton Live 12**. The script talks to the
DM1000's Remote Layer (its Pro Tools / HUI mode) and turns the motor faders, encoders, keys and displays
into a Live controller: mixing, devices, custom layouts, clip editing, step sequencers for MIDI, drum and
audio clips, a clip launcher, browsing and transport.

> Unofficial project. Not affiliated with or endorsed by Yamaha or Ableton.

Version **1.0**, for Live 12.

---

## Features

**Mixing**: 16 motor faders on Live's dB scale, pan and sends A–E on the encoders with LED rings, [SEL] /
[ON] / [SOLO] / record-ready / monitoring, meters, 4-character names, a song-position counter, a 16-track
window (Live's red box) with returns and master pinnable to the right, and flip in every mode.

**Encoder modes**
- **Device**: 16 parameters of any device or plug-in, eight lockable device slots on ROUTING [1]–[8],
  rack chains, and respect for Live's Lock to Control Surface.
- **Custom**: any parameters from any devices, 8 banks of 16.
- **Clip**: audio clips (gain, pitch, warp, loop, markers …) and MIDI clips (transpose, velocity, dynamics,
  length, quantize, swing, nudge …), plus a new-clip menu on INSERT.
- **Clip launcher** (OPTION + [AUX6]): [SEL]/[SOLO]/[ON] as a 3-scene × 16-track grid.
- **Inputs / Outputs**: each track's routing from the encoders.

**Step editor** ([AUX6] from clip mode), three views of the clip in Live's Clip View:
- **MIDI**: a 16-step sequencer with layers (note, length, roll, delay, velocity, chance), chords, scale lock
  (12 scales, or Live 12's key and scale), glide, default velocity and page tools.
- **Drum** (Drum Rack tracks): a 3-pad × 16-step matrix with the same layers, pad mute / solo and
  euclidean patterns.
- **Audio**: per-step Volume, Pan, sends or any parameter as clip envelopes, step mute, accent, and Nudge
  (moving the hit on a step with Live's warp markers).
- **Clip envelopes** in every view: a parameter value per step on 8 lanes (ROUTING [1]–[8]).

**Settings menu** on [F1]: tempo, groove, swing, metronome, launch / record quantize, overdub, automation
arm, and the step editor's settings and page tools.

**Browsing**: find, try and insert presets, devices and samples from the desk.

**Transport and session**: play / stop, loop, metronome, punch, locators, scrub / shuttle, scenes,
capture, undo / redo, delete / duplicate of tracks, scenes, devices and clips.

**Joystick**: any two parameters as an X/Y pad.

**Saved with your Set**: device slots, custom banks, the joystick pair, envelope lanes; step editor settings
travel in each clip's name.

See the **[user manual](docs/MANUAL.md)** for everything a player needs.

---

## Requirements

- Ableton Live 12.
- Yamaha DM1000 with its Remote Layer (TARGET ProTools), connected by USB (TO HOST), three DAW ports.
- The Yamaha USB-MIDI driver.

## Installation

1. Quit Live.
2. Copy `src/DM1000HUI`, `src/DM1000HUI_2` and `src/DM1000HUI_3` (or the three folders of a build zip) into
   the User Library's *Remote Scripts* folder, e.g. `Documents\Ableton\User Library\Remote Scripts\`.
   Delete old copies first.
3. DM1000: [SETUP] → MIDI/Host → DAW = USB, three ports in a row; [REMOTE 1] → TARGET = ProTools.
4. Live: Settings → Link, Tempo & MIDI → Control Surfaces `DM1000HUI`, `DM1000HUI_2`, `DM1000HUI_3` on the three
   ports in order (input and output).

Details and a suggested User Defined Key layout: [the manual](docs/MANUAL.md), section 1.

---

## What's where

```
src/DM1000HUI/      the script (all code)                  -> faders 1-8, display, master section
src/DM1000HUI_2/    __init__.py only (loads ../DM1000HUI)   -> faders 9-16
src/DM1000HUI_3/    __init__.py only                        -> joystick / ROUTING port
docs/MANUAL.md            user manual
docs/DEVELOPERS.md        developer guide: architecture, the HUI protocol, the harness, recipes
harness/                  the mock-Live test harness (Python 3) and its reviewed outputs (harness/golden/)
mkbuild.sh, regress.sh    build a zip / compare two builds with the harness
```

Builds: `./mkbuild.sh 1.0` stamps the version, runs the checks and writes `builds/DM1000HUI_1.0.zip`
(the three script folders). The scripts are bash; on Windows run them in WSL.

## Bug reports

Set `DEBUG = True` in `src/DM1000HUI/settings.py`, reproduce the problem and send Live's `Log.txt`. Each start
logs `DM1000HUI loaded: version …`.
