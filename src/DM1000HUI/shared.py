# State shared by the three script instances, plus small helpers used everywhere.
import sys
import types

# State shared by all instances. It lives in sys.modules so it survives Live re-creating the
# scripts (on every Set load); _forget_set() drops what belongs to the previous Set.
_SHARED = sys.modules.get('dm1000hui_shared')
if _SHARED is None:
    _SHARED = types.ModuleType('dm1000hui_shared')
    sys.modules['dm1000hui_shared'] = _SHARED
_SHARED_FIELDS = (                                  # every shared field, with its starting value
    # instances, track window, selection
    ('instances', []), ('base', 0), ('pin', False), ('pin_time', 0.0),
    ('selected', []),                               # the track selected on the mixer (a list of one)
    ('held', {}),                                   # (instance, strip) -> time a [SEL] went down
    ('last_key', None),                             # key de-duplication across ports
    # modes and modifiers
    ('mode', -1), ('prev_mode', -1), ('flip', False), ('flip_time', 0.0),
    ('alt', False), ('option', False), ('del_held', False), ('dup_held', False),
    ('wheel', None), ('shuttle', 0), ('repeat', None), ('play_down', 0.0),
    ('patch_last', None), ('patch_menu', 0),
    # faders
    ('curve', None), ('curves', {}), ('stepped', {}),
    # device mode, slots, Live's lock
    ('dev', None), ('dev_params', []), ('dev_bank_names', []), ('dev_land', None),
    ('lcd_group', 0), ('appoint_log', False), ('dead_log', 0.0), ('chain_note', None),
    ('slots', [None] * 8), ('active_slot', None), ('show_slot', None), ('effect_down', 0.0),
    ('live_lock', None), ('lock_again', None),
    # 2x40 overlay messages
    ('overlay', None), ('overlay_until', 0.0),
    # custom mode
    ('custom', [None] * 16 * 8), ('cust_bank', 0), ('cust_assign', False), ('cust_target', None),
    ('cust_last', None), ('custom_down', 0.0), ('cust_menu', 0),
    # browsing
    ('browse', None), ('browse_quiet', 0.0),
    # clip mode
    ('clip_grid', 4), ('clip_group', 0), ('clip_seen', None), ('quant_strength', 1.0),
    ('undo_open', None),                            # (gesture key, last edit time) of an open undo step
    # step editor
    ('step_grid', 2), ('step_page', 0), ('step_key', 0), ('step_scale', 11), ('step_lock', False),
    ('step_sel', None), ('step_mem', {}), ('step_cache', None), ('step_clip_seen', None),
    ('step_solo', {}), ('step_prev_flip', False), ('step_last_pitch', 60),
    ('step_chord_view', None), ('step_layer', 0), ('step_deflen', 3), ('step_defvel', 99), ('step_from_live', False), ('step_accent_mem', {}),
    ('step_on', {}), ('step_marked', False), ('step_settings_dirty', False),
    ('step_group', 0), ('step_settings_before', None),
    ('lanes', []),                                  # lock lanes: [[track, [8 parameters]], ...]
    ('lane_sel', None), ('lane_assign', None), ('lane_assign_from', None), ('lane_cache', {}),
    ('lane_down', {}), ('audio_kit', False), ('audio_pot', None), ('warp_cache', None), ('lane_pick', None), ('lane_rel', None), ('lane_has', {}),
    ('drum_off', False), ('drum_win', 0), ('drum_focus', 0), ('drum_cache', None), ('drum_rec', None), ('drum_hits', 4), ('drum_rot', 0), ('drum_errors', set()),   # the drum view
    ('step_follow', False),                         # Page follow: the editor's page follows the playhead
    ('launcher', False), ('launch_scene', 0),         # clip mode's launcher view: on?, first scene shown
    ('menu', False), ('menu_page', {}),             # the [F1] menu: open?, {in editor?: group shown}
    ('new_clip_play', True),                        # a new clip from INSERT's menu starts playing
    ('new_clip', None),                             # INSERT's clip-length menu while it is open
    ('new_clip_len', (4, False)),                   # its last choice: (1-16, in beats?)
    # joystick
    ('joy_learn', None), ('joy_map', []), ('joy_on', True),
    # saved with the Set
    ('set_id', None), ('state_text', None), ('song', None),
)
for _name, _default in _SHARED_FIELDS:
    if not hasattr(_SHARED, _name):
        setattr(_SHARED, _name, _default)

def _flag(t, name):
    # Read a boolean track property; the master track lacks some (mute, solo, arm).
    try:
        return bool(getattr(t, name))
    except Exception:
        return False


def _set_flag(t, name, value):
    try:
        setattr(t, name, value)
    except Exception:
        pass


def _sends(t):
    return list(getattr(t.mixer_device, 'sends', []) or [])
