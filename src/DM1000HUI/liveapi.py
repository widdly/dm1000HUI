# Live API calls that need care, in one place: a MIDI clip's notes, an audio clip's warp markers.
# Live 12's note API: get_notes_extended / remove_notes_extended (always called with keywords:
# from_time, from_pitch, time_span, pitch_span), add_new_notes with Live.Clip.MidiNoteSpecification,
# and get_all_notes_extended / remove_notes_by_id for "every note".
# Everything here takes and returns notes as [pitch, time, duration, velocity, mute, probability]
# (probability 0-1, Live 11+'s Chance; a row without it is written with 1.0).
import sys
import Live


def _row(n):
    return [n.pitch, n.start_time, n.duration, n.velocity, bool(n.mute), float(getattr(n, "probability", 1.0))]


def notes_get(clip, t, dt, pitch=0, pspan=128):
    # The notes starting in [t, t + dt) with pitch in [pitch, pitch + pspan).
    found = clip.get_notes_extended(from_time=t, from_pitch=pitch, time_span=dt, pitch_span=pspan)
    return [_row(n) for n in found]


def notes_remove(clip, t, dt, pitch=0, pspan=128):
    clip.remove_notes_extended(from_time=t, from_pitch=pitch, time_span=dt, pitch_span=pspan)


def notes_add(clip, notes):
    if not notes:
        return
    spec = Live.Clip.MidiNoteSpecification
    clip.add_new_notes(tuple(spec(pitch=int(n[0]), start_time=float(n[1]), duration=float(n[2]),
                                  velocity=float(n[3]), mute=bool(n[4]) if len(n) > 4 else False,
                                  probability=float(n[5]) if len(n) > 5 else 1.0)
                             for n in notes))


def notes_all(clip):
    # Every note of the clip, wherever it is.
    return [_row(n) for n in clip.get_all_notes_extended()]


def notes_replace_all(clip, notes):
    clip.remove_notes_by_id(tuple(n.note_id for n in clip.get_all_notes_extended()))
    notes_add(clip, notes)


def api_report():
    # One line for Log.txt.
    return "Python %d.%d" % (sys.version_info[0], sys.version_info[1])


# An audio clip's warp markers (Live 11+ API). A marker is (beat_time, sample_time): beats in clip
# time (as loop_start), sample_time in seconds (Live.Clip.WarpMarker takes seconds: MxDCore makes
# one from beat_to_sample_time() / sample_rate).
def warp_list(clip):
    return [(float(m.beat_time), float(m.sample_time)) for m in clip.warp_markers]


def warp_add(clip, beat):
    # A marker at beat that keeps the audio where it is. False if beat is outside the sample.
    samples = clip.beat_to_sample_time(beat)
    if samples < 0 or samples > clip.sample_length:
        return False
    clip.add_warp_marker(Live.Clip.WarpMarker(beat_time=float(beat),
                                              sample_time=samples / float(clip.sample_rate)))
    return True


def warp_move(clip, beat, distance):
    # Move the marker at beat (its exact beat_time, from warp_list) by distance beats.
    clip.move_warp_marker(float(beat), float(distance))
