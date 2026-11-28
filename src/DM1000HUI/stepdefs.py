# Step editor tables: chords, scales, grids, layers, lengths, rolls, the Settings page and the
# clip-name tag. Plain values only (no Live objects).
import re
from .settings import NOTE_NAMES

# Chords with scale lock off: (name, semitones above the root). Names fit a 4-character strip.
STEP_CHORDS = (("", ()), ("maj", (4, 7)), ("min", (3, 7)), ("dim", (3, 6)), ("aug", (4, 8)),
               ("sus2", (2, 7)), ("sus4", (5, 7)), ("6", (4, 7, 9)), ("m6", (3, 7, 9)),
               ("7", (4, 7, 10)), ("maj7", (4, 7, 11)), ("m7", (3, 7, 10)), ("mMa7", (3, 7, 11)),
               ("m7b5", (3, 6, 10)), ("dim7", (3, 6, 9)), ("7su4", (5, 7, 10)),
               ("add9", (4, 7, 14)), ("mad9", (3, 7, 14)), ("9", (4, 7, 10, 14)),
               ("maj9", (4, 7, 11, 14)), ("m9", (3, 7, 10, 14)), ("7b9", (4, 7, 10, 13)),
               ("11", (4, 7, 10, 14, 17)), ("m11", (3, 7, 10, 14, 17)),
               ("13", (4, 7, 10, 14, 21)), ("Ma13", (4, 7, 11, 14, 21)), ("m13", (3, 7, 10, 14, 21)),
               ("pwr", (7,)), ("oct", (12,)))
# Chords with scale lock on: stacked from the scale, the step's note as root. (name, scale
# degrees above the root: 2 = a third up in the scale, 4 = a fifth ...)
STEP_DIATONIC = (("", ()), ("tri", (2, 4)), ("7th", (2, 4, 6)), ("9th", (2, 4, 6, 8)),
                 ("11th", (2, 4, 6, 8, 10)), ("13th", (2, 4, 6, 8, 10, 12)),
                 ("sus2", (1, 4)), ("sus4", (3, 4)))
STEP_SCALES = (("Pent Maj", (0, 2, 4, 7, 9)), ("Pent Min", (0, 3, 5, 7, 10)),
               ("Major", (0, 2, 4, 5, 7, 9, 11)), ("Minor", (0, 2, 3, 5, 7, 8, 10)),
               ("Harm Min", (0, 2, 3, 5, 7, 8, 11)), ("Mel Min", (0, 2, 3, 5, 7, 9, 11)),
               ("Dorian", (0, 2, 3, 5, 7, 9, 10)), ("Phrygian", (0, 1, 3, 5, 7, 8, 10)),
               ("Lydian", (0, 2, 4, 6, 7, 9, 11)), ("Mixolyd", (0, 2, 4, 5, 7, 9, 10)),
               ("Locrian", (0, 1, 3, 5, 6, 8, 10)),
               ("Chromatic", tuple(range(12))))
CHROMATIC = len(STEP_SCALES) - 1
GUESS_SCALES = 6            # the guess from a clip's notes picks among the first six (not the modes)
# The scale degree (1-7) each scale note is, in the same order as STEP_SCALES' intervals.
SCALE_DEGREES = ((1, 2, 3, 5, 6), (1, 3, 4, 5, 7)) + ((1, 2, 3, 4, 5, 6, 7),) * 9 + ((),)
# Scale lock snapping: the degree a note this many semitones above the key belongs to
# (b2 -> 2, b3 / 3 -> 3, b5 -> 5, b6 / 6 -> 6, b7 / 7 -> 7).
INTERVAL_DEGREE = (1, 2, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7)
# grid choices: (label, Live GridQuantization name, triplet, step length in beats)
STEP_GRIDS = (("1/32", "g_thirtysecond", False, 0.125), ("1/16T", "g_sixteenth", True, 0.25 * 2 / 3),
              ("1/16", "g_sixteenth", False, 0.25), ("1/8T", "g_eighth", True, 0.5 * 2 / 3),
              ("1/8", "g_eighth", False, 0.5), ("1/4", "g_quarter", False, 1.0))
GRID_16 = 2
STEP_PAGE = 16
STEP_DEFAULT_VEL = 100
WIN_BEFORE = 0.25           # a step's window: this many steps before its grid line ...
WIN_AFTER = 0.75            # ... to this many after (notes starting there belong to the step)
PLAYHEAD_MIN = 2            # meter segments the playhead always lights (empty / quiet steps)
UNDO_QUIET = 0.5            # an undo step closes after this long without an edit (s)
LAYERS = ("Note", "Len", "Roll", "Dly", "Vel", "Chnc")
LAYER_NAMES = ("Note", "Length", "Roll", "Delay", "Velocity", "Chance")
L_NOTE, L_LEN, L_ROLL, L_DELAY, L_VEL, L_CHANCE = range(6)
CHANCE_STEP = 0.05          # Chance layer: 5 % a click (ALT/FINE: 1 %)
# note lengths offered on the Length layer, in steps
LENGTHS = (0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0)
# rolls: repeats spaced at a rate (a fraction of a step) that fill the note's whole length
ROLL_RATES = (0.5, 1.0 / 3, 0.25, 1.0 / 6, 0.125)
ROLL_LABELS = ("1/2", "1/3", "1/4", "1/6", "1/8")
ROLLS = ((0.0, ""),) + tuple((r, sh) for sh in ("", "up", "dn") for r in ROLL_RATES)
MAX_DELAY = 0.45            # Delay layer limits, in steps (the step's window: -0.25 .. +0.75)
DELAY_STEP = 0.05           # Delay layer: 5 % of a step per click (ALT/FINE: 1 %)
# The step editor's settings (NOTES / STEPS groups of the [F1] menu). (strip name, 2x40 name, shared field holding
# the value (an index), number of values, wraps round). Shown 4 at a time over the knobs.
STEP_SETTINGS = (("Key", "Key", "step_key", 12, True),
                 ("Scal", "Scale", "step_scale", len(STEP_SCALES), False),
                 ("Lock", "Lock", "step_lock", 2, False),
                 ("Grid", "Grid", "step_grid", len(STEP_GRIDS), False),
                 ("Len", "New len", "step_deflen", len(LENGTHS), False),
                 ("Vel", "Def vel", "step_defvel", 127, False))
# key | scale | grid | L (scale lock) | new-step length [| N (drum view off)] [| V<default velocity>,
# when not STEP_DEFAULT_VEL]
NAME_TAG = re.compile(r"\s*\[([A-G]#?)\|([^|\]]+)\|([^|\]]+)\|(L?)\|([^|\]]+)(?:\|(N))?(?:\|V(\d+))?\]\s*$")


def _setting_text(field, v):
    # A setting's value as the Settings page shows it.
    if field == "step_key":
        return NOTE_NAMES[v]
    if field == "step_scale":
        return STEP_SCALES[v][0]
    if field == "step_lock":
        return "on" if v else "off"
    if field == "step_grid":
        return STEP_GRIDS[v][0]
    if field == "step_defvel":
        return "%d" % (v + 1)
    return _len_text(LENGTHS[v])


def _len_text(v):
    # A length in steps for a 4-character strip: "1/8", "3/4", "1", "1.5", "2st".
    for num, den in ((1, 8), (1, 4), (1, 2), (3, 4)):
        if abs(v - float(num) / den) < 1e-3:
            return "%d/%d" % (num, den)
    if abs(v - round(v)) < 1e-3:
        return "%d" % round(v) if v < 2 else "%dst" % round(v)
    return ("%.2f" % v).rstrip("0")[:4]
