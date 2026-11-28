# Settings and fixed values for the DM1000HUI script: version, DEBUG, key assignments,
# timings and the clip-mode layouts. Change DEBUG here to log every MIDI message.

CUSTOM_BANKS = 8        # banks of 16 custom V-pots, chosen with Tab Scroll in custom mode
STATE_KEY = "dm1000hui_state"      # Song data saved in the Live Set
STATE_ID_KEY = "dm1000hui_set_id"   # identifies the Set the data belongs to
STATE_TICKS = 20                    # check / store every ~2 s
POS_BLINK_TICKS = 8     # the 2x40's bottom-right position (e.g. 3/7) alternates with the value (ticks)

VERSION = "1.0"   # bumped on every release; logged at startup so installs can be checked
DEBUG = False           # True: log every MIDI message to Live's Log.txt (for fault-finding)
HELD_TIMEOUT = 15.0       # a SEL button counts as held for at most this long (s)
PING_TICKS = 10         # HUI spec: ping about once a second (update_display runs every ~100 ms)
OFFLINE_PINGS = 3       # unanswered pings in a row before the surface counts as offline
CLEAR_AGAIN_TICKS = 20  # zero the unused meters once more this long after coming online
STARTUP_RESEND = (35, 55)  # ticks (~3.5 s, ~5.5 s) after coming online:
                            # send the whole state again.
                            # The desk ignores what arrives straight after it first answers.
METER_HOLD_POLLS = 3    # meters show the highest of the last N polls (steady, and no step-by-step fall)
NUM_STRIPS = 8          # faders per HUI unit (port)
PAGE_SIZE = 16          # tracks in the window = faders on the whole DM1000
BANK_STEP = 8           # bank buttons slide the window by this many tracks
# The DM1000 reports 'touch' and the in-flight position for faders its motors move, so
# touch cannot tell user moves from our own. Instead, after we move a fader we ignore
# everything it reports for that strip until it has been quiet for SETTLE seconds.
ECHO_WINDOW = 0.8       # minimum time to ignore a strip after we move it (s)
SETTLE = 0.35           # ...and keep ignoring while it is still reporting, until quiet this long (s)
ECHO_MAX = 3.0          # never ignore longer than this after our last move (s)
SAME_TOL = 48           # 14-bit units; Live->surface sends this close to a just-received surface value are skipped
ECHO_BACK_DELAY = 0.10  # confirm the final position to the surface after this much quiet (s)
MIRROR_INTERVAL = 0.03  # while the finger moves, mirror each new position back at most this often (s)
# Desk fader scale: printed dB mark -> 14-bit wire value, measured on this DM1000 by setting
# faders to each printed mark by hand (value at touch release; faders 3, 4 and 6). The desk
# sends its maximum (16352) from about +5 up, so the top of travel is mapped to Live's +6 dB
# maximum and the fader is not pulled back when pushed to the top. -50 is uncertain.
TAPER_DB  = (-150.0, -50.0, -40.0, -30.0, -20.0, -15.0, -10.0,  -5.0,   0.0,   5.0,   6.0,  10.0)
TAPER_RAW = (     0,   736,  2304,  3104,  4704,  6272,  8224, 10500, 12400, 15650, 16320, 16383)
CURVE_POINTS = 400      # resolution of Live's value <-> dB table (read once from Live)
METER_STEREO = True     # True: left and right meters. False: one meter per strip (louder of L/R).
# Third port = the DM1000's surround joystick (MCS PANNER, channel 15: BE 02 = X, BE 03 = Y, 1..127).
JOY_CHANNEL = 14        # zero-based MIDI channel of the joystick messages (status 0xBE)
# ROUTING buttons 1-8 (same port): press = BE 00 n, release = BE 01 n, with n in two-column
# order (buttons 1..8 -> n 0,4,1,5,2,6,3,7). DIRECT = n 8. STEREO sends nothing in this layer. LED on = BE 00 n, off = BE 01 n.
ROUTE_N = (0, 4, 1, 5, 2, 6, 3, 7)  # wire number for buttons 1..8
ROUTE_DEVICES = True    # routing 1-8 = locked device slots, DIRECT = free hand (see _route_press)
SLOT_HOLD = 1.0         # hold a routing button this long (s) to clear its slot
SLOT_BLINK_TICKS = 5    # filled-but-inactive slot LEDs blink: on / off this many ticks (~0.5 s)
JOY_X = None            # joystick left/right when no device pair is assigned: None, "pan", "volume", "send A"..
JOY_Y = None            # joystick front/back when no device pair is assigned
# [F1] opens the settings menu (menu.py). Joystick -> two device parameters: OPTION + F1, then
# turn two knobs (V-pots in device mode or the Insert-page knobs): the first becomes X, the second
# Y. The pair stays locked (also when another device or track is selected) until OPTION + F1 is
# pressed again, which releases it.
JOY_ASSIGN_KEY = (0x1B, 0)  # F1 (the same message as [METER])
JOY_Y_INVERT = True         # True: pushing the joystick forward lowers Y (matches Live's X/Y pads)
JOY_X_FILLER = 16       # the desk sends X = 1 as filler with front/back-only moves: an X of 1 is
                        # ignored when the last real X was above this (a jump, not a move to the left)

# HUI zones / ports
ZONE_ASSIGN = 0x0B      # encoder mode keys: port 2 = PAN, ports 7,6,5,4,3 = SEND A,B,C,D,E (AUX 1-5)
# Key that toggles pinning the returns + master to the right-hand strips: the User Defined Key
# set to DAW EDIT TOOL (zone 08 port 6).
PIN_KEYS = ((0x08, 6),)
PIN_LED = (0x08, 6)                 # LED lit while pinned (if the desk lets the host drive it)
PIN_DEFAULT = False                 # True: start with returns + master pinned
FLIP_KEY = (0x0C, 3)       # FADER MODE [FADER/AUX] key: (zone, port). Change if the log shows another key.
ZONE_NAV = 0x0A         # ports: 0 chan left, 1 bank left, 2 chan right, 3 bank right
ZONE_TRANSPORT = 0x0E
P_TOUCH, P_SELECT, P_MUTE, P_SOLO, P_AUTO, P_VSEL, P_INSERT, P_REC = range(8)
PORT_NAMES = {1: 'SELECT', 2: 'MUTE', 3: 'SOLO', 7: 'REC'}
T_TALKBACK, T_REWIND, T_FFWD, T_STOP, T_PLAY, T_REC = range(6)

PING = (0x90, 0x00, 0x00)


METER_HOLD = 2.0        # seconds after the surface comes online before live meter data is sent
METERS = True           # send Live's track meters to the strips (HUI poly aftertouch)
NAMES = True            # send 4-character track names to the strip displays (HUI SysEx)
JOG_BEATS = 0.25        # Parameter wheel in SCRUB mode: beats per click (x speed); 0.25 = a 16th
# The Parameter wheel sends B0 0D vv only in SCRUB / SHUTTLE mode (keys DAW SCRUB = zone 0D port 5,
# DAW SHUTTLE = port 6 on User Defined keys); the host confirms the mode by lighting the key.
# DAW functions on the User Defined keys (manual p.214) -> what they do in Live. (zone, port) are
# the HUI keys the DM1000 sends for them. LED shows the state where Live has one.
DAW_KEYS = {
    (0x0F, 2): "metronome",        # DAW ONLINE: metronome on/off
    (0x0F, 4): "overdub",          # DAW QUICKPUNCH: arrangement overdub on/off
    (0x10, 0): "to_loop_start",    # DAW AUDITION: playhead to the loop start
    (0x10, 1): "punch_in",         # DAW PRE: punch-in on/off
    (0x10, 2): "loop_in",          # DAW IN: loop start = playhead (loop end stays)
    (0x10, 3): "loop_out",         # DAW OUT: loop end = playhead
    (0x10, 4): "punch_out",        # DAW POST: punch-out on/off
    (0x17, 2): "auto_arm",         # DAW AUTO FADER: automation arm (session automation record)
    (0x18, 2): "re_enable",        # DAW AUTO READ: re-enable automation
    (0x18, 4): "session_rec",      # DAW AUTO WRITE: session record on/off
    (0x19, 2): "monitor",          # DAW AUTO STATUS: (same)
    (0x19, 4): "capture",          # DAW CREATE GROUP: capture MIDI
    (0x19, 3): "tap",              # DAW SUSPEND GROUP: tap tempo
    (0x09, 0): "view",             # DAW WIN MIX/EDIT: Session <-> Arrangement view
    (0x09, 2): "prev_cue",         # DAW WIN TRANSPORT: previous locator
    (0x09, 3): "set_cue",          # DAW WIN MEM-LOC: add / delete a locator at the playhead
    (0x09, 4): "next_cue",         # DAW WIN STATUS: next locator
    (0x08, 2): "browser",          # DAW EDIT MODE: show / hide the browser
    (0x08, 1): "redo",             # DAW SHIFT/ADD: redo
    (0x0C, 6): "arm_all",          # DAW REC/RDY ALL: arm all tracks, or disarm all if any is armed
    (0x18, 5): "scene_fire",       # DAW AUTO TOUCH: launch the selected scene
    (0x18, 1): "capture_scene",    # DAW AUTO LATCH: capture and insert scene
    (0x18, 3): "stop_clips",       # DAW AUTO OFF: stop all clips
    (0x18, 0): "back_to_arr",      # DAW AUTO TRIM: back to arrangement (lit while available)
    (0x17, 1): "input_patch",      # DAW AUTO PAN: input patch mode on / off (lit while on)
    (0x17, 0): "output_patch",     # DAW AUTO PLUGIN: output patch mode on / off (lit while on)
    (0x17, 5): "unmute_all",       # DAW AUTO MUTE: unmute all tracks
    (0x17, 4): "unsolo_all",       # DAW AUTO SEND: unsolo all tracks
    (0x08, 7): "scene_step",       # DAW SAVE: next scene (OPTION/ALL held: previous scene)
}
OPTION_KEYS = ((0x19, 5), (0x08, 5))  # DISPLAY ACCESS [PAIR/GROUP] (no LED) or DAW OPTION/ALL held: V-pot push resets to default, [SEL] resets the fader; [ON]/[SOLO] act on all tracks
ON_FLASH_TICKS = 5      # [ON] of armed (and not muted) tracks flashes: on / off this many ticks
ALT_KEY = (0x08, 4)     # DAW ALT/FINE held: fine V-pot / LCD-knob steps; [INC]/[DEC] go to the last / first device
INC_KEY = (0x14, 0)     # [INC] (data entry, HUI "enter"; seen in the log): next device on the track
DEC_KEY = (0x1B, 7)     # [DEC] (HUI "f8/esc"; seen in the log): previous device
TAP_FLASH = True        # tap-tempo key LED flashes on each beat while Live is playing
TAP_FLASH_ON = 0.25     # ...lit for this part of each beat
FINE = 0.25             # step factor while ALT/FINE is held
ZONE_WHEEL = 0x0D
WHEEL_SCRUB, WHEEL_SHUTTLE = 5, 6
SHUTTLE_BEATS = 0.125   # SHUTTLE: beats moved per 100 ms for each step of wheel speed
SHUTTLE_MAX = 32        # SHUTTLE: top speed (wheel steps)
REPEAT_DELAY = 0.4      # REW / FF: auto-repeat after this long held (s)
REPEAT_BEATS = 2.0      # ...jumping this many beats every 0.1 s
ZONE_TRANSPORT2 = 0x0F  # port 0 RTZ, 1 END, 3 LOOP
ZONE_EDIT = 0x08        # port 3 UNDO
MODE_SHORT = {-1: ' Pan', 0: 'SndA', 1: 'SndB', 2: 'SndC', 3: 'SndD', 4: 'SndE'}
# HUI meter steps: level 1..12 when the signal is at least this many dB
METER_STEPS = ((0.0, 12), (-2.0, 11), (-4.0, 10), (-6.0, 9), (-8.0, 8), (-10.0, 7),
               (-14.0, 6), (-20.0, 5), (-30.0, 4), (-40.0, 3), (-50.0, 2), (-60.0, 1))
LOCK_AGAIN = 2.0        # a blocked key pressed again within this many seconds releases Live's lock
FLIP_DEBOUNCE = 0.3     # the DM1000 sends some keys on both ports; toggle only once (s)

MODE_PAN = -1                                        # V-pot mode: pan, or 0..4 = send A..E
ASSIGN_MODES = {2: MODE_PAN, 7: 0, 6: 1, 5: 2, 4: 3, 3: 4}   # assign-key port -> mode
MODE_NAMES = {-1: 'Pan', 0: 'Send A', 1: 'Send B', 2: 'Send C', 3: 'Send D', 4: 'Send E', 10: 'Device',
              20: 'Input patch', 21: 'Output patch'}
MODE_INPUT, MODE_OUTPUT = 20, 21    # patch modes: the encoders choose each track's input / output
MODE_CUSTOM = 30        # custom: each V-pot controls a parameter assigned to it (any device, any track)
MODE_NAMES[30] = 'Custom'
CUSTOM_KEY = (0x17, 3)  # DAW AUTO SEND MUTE: short press = custom mode, hold = custom assign mode
CUSTOM_HOLD = 1.0       # seconds to hold the custom key for assign mode
DELETE_KEY = (0x0C, 2)  # DAW AUTO SUSPEND: hold + [SEL] / [EFFECT] / slot / V-pot / scene key: delete
DUP_KEY = (0x19, 1)     # DAW MONITOR STATUS: hold + the same: duplicate
PLAY_HOLD = 1.0         # hold PLAY this long: stop and return to the start
MONITOR_NAMES = ("In", "Auto", "Off")
BROWSE_AUTO_DELAY = 0.3     # COMPARE browsing loads the entry the V-pot rests on this long (s), so a
                            # fast spin loads only the last
PATCH_MODES = (MODE_INPUT, MODE_OUTPUT)
# ---- device mode: the V-pots control the blue-hand device ----
MODE_DEVICE = 10        # V-pot mode: the 16 V-pots control a page of 16 device parameters
DEV_PAGE = 16           # parameters per page (one per V-pot across the whole desk)
ROUTE_DIRECT = 8        # routing DIRECT button (joystick port, n 8): toggle device mode, LED lit in it
DEV_NEXT_KEY = (0x09, 5)  # DISPLAY ACCESS [EFFECT]: short press = step into a rack's first chain /
                          # back out of it; held >= EFFECT_HOLD = hot-swap the controlled device
EFFECT_HOLD = 1.0
LCD_KNOB_CC = 0x48      # the 4 knobs below the display (Insert page): CC 0x48-0x4B, relative
LCD_KNOB_DIV = 8.0      # the Parameter wheel sends +-8 per click (+-24 fast) for these: /8 = V-pot feel
LCD_RING_CC = 0x18      # their on-screen value indicators (as on the DM2000)
SCROLL_CC = 0x4C        # Tab Scroll left / right buttons (HUI scroll, relative)
DEV_STEP = 0.01         # device parameter change per V-pot click, as a fraction of its range
DEVICE_SCRIBBLES = True # in device mode the strip displays show parameter names
OVERLAY_TIME = 1.5      # seconds the device / page name stays on the 2x40 display
# ---- time counter (LCD COUNTER field; 8 digits, HUI SysEx zone 0x11) ----
COUNTER = "beats"       # "beats" (bars.beats.sixteenths), "smpte" (hh.mm.ss.ff) or None (off)
COUNTER_SMPTE = "smpte_25"  # Live.Song.TimeFormat used for "smpte": smpte_24/25/29/30/30_drop
ZONE_COUNTER_LEDS = 0x16    # format indicators: port 0 TIME CODE, 1 FEET, 2 BEATS
# HUI "parameter edit" zone 0x1C = the controls on the Insert page of the LCD (cursor + ENTER):
ZONE_PARAM = 0x1C
PE_INSERT, PE_ASSIGN, PE_SEL1, PE_BYPASS, PE_COMPARE = 0, 1, 2, 6, 7   # SEL1..4 = ports 2..5
# ASSIGN = hot-swap browser; COMPARE = device off while held; INSERT = browser to add a device
# after the current one (Live inserts what is chosen there after the selected device).
PAN_STEP = 0.02         # pan change per V-pot click
SEND_STEP = 0.015       # send level change per V-pot click


# ---- clip mode: the 16 V-pots control Live's detail clip (the clip in the Clip View) ----
MODE_CLIP = 40
MODE_STEP = 50          # step editor on a MIDI clip ([AUX6] again from clip mode; stepedit.py)
STEP_KEYS_ALLOWED = ("_key_wheel", "_key_rew_ff", "_key_locate", "_key_transport", "_key_inc_dec",
                     "_key_alt", "_key_option", "_key_delete_dup", "_key_undo", "_key_clip",
                     "_key_joy_assign")   # keys that still work in the step editor (+ most DAW keys)
MODE_NAMES[MODE_CLIP] = 'Clip'
MODE_NAMES[MODE_STEP] = 'Step editor'
CLIP_KEY = (0x0C, 1)    # AUX SELECT [AUX6]: clip mode on / off ([SEL] on the selected track switches views)
NEW_CLIP_MAX = 16       # INSERT's clip-length menu (MIDI tracks): 1-16 bars, or beats with ALT/FINE
CLIP_COLOURS = 70       # Live's clip colour palette (color_index 0-69)
CLIP_BUTTONS = ("launch", "clear", "duplicate", "crop", "dupclip")   # press-only: a flipped fader acts on touch
QUANT_GRIDS = ((1, "1/4"), (2, "1/8"), (3, "1/8T"), (4, "1/8+T"), (5, "1/16"), (6, "1/16T"),
               (7, "1/16+T"), (8, "1/32"))           # Live.Song.RecordingQuantization values
WARP_NAMES = {0: "Beats", 1: "Tones", 2: "Texture", 3: "Re-Pitch", 4: "Complex", 5: "REX", 6: "Pro"}
CLIP_LAYOUT_AUDIO = (   # (key, long name, 4-character name), groups of four: Sound, Loop, Clip, Edit
    ("gain", "Gain", "Gain"), ("transpose", "Transpose", "Trns"), ("detune", "Detune", "Detn"),
    ("warp", "Warp", "Warp"),
    ("loop", "Loop", "Loop"), ("position", "Position", "Pos"), ("length", "Length", "Len"),
    ("start", "Start", "Strt"),
    ("end", "End", "End"), ("colour", "Colour", "Colr"), ("launch", "Launch", "Play"),
    ("clear", "Clear Env", "ClEn"),
    ("ram", "RAM", "RAM"), ("crop", "Crop", "Crop"), ("active", "Clip On", "On"),
    ("dupclip", "Dup Clip", "DupC"))
CLIP_LAYOUT_MIDI = (    # groups of four: Notes, Timing, Loop, Clip
    ("ntrans", "Transpose", "Trns"), ("nvel", "Velocity", "Vel"), ("dyn", "Dynamics", "Dyn"),
    ("nlen", "Note Len", "NLen"),
    ("quantize", "Quantize", "Qntz"), ("strength", "Strength", "Strg"), ("swing", "Swing", "Swng"),
    ("nudge", "Nudge", "Ndge"),
    ("loop", "Loop", "Loop"), ("position", "Position", "Pos"), ("length", "Length", "Len"),
    ("start", "Start", "Strt"),
    ("end", "End", "End"), ("colour", "Colour", "Colr"), ("launch", "Launch", "Play"),
    ("duplicate", "Duplicate", "Dupl"))


NOTE_KEYS = ("ntrans", "nvel", "dyn", "nlen", "swing", "nudge")   # MIDI clips: rewrite all the notes
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
