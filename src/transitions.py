"""
Transitions Module
Provides various transition effects between video clips.
"""

import random
import numpy as np
from moviepy import CompositeVideoClip, concatenate_videoclips, VideoClip

TRANSITION_TYPES = ["crossfade", "slide_left", "slide_right", "fade_black", "fade_white"]


def get_random_transition():
    return random.choice(TRANSITION_TYPES)


def apply_slide(clip_a, clip_b, duration, direction="left"):
    w, h = clip_a.size
    total_duration = clip_a.duration + clip_b.duration - duration

    def make_frame(t):
        if t < clip_a.duration - duration:
            return clip_a.get_frame(t)
        elif t < clip_a.duration:
            progress = (t - (clip_a.duration - duration)) / duration
            offset = int(w * progress)
            frame_a = clip_a.get_frame(t)
            t_b = t - (clip_a.duration - duration)
            frame_b = clip_b.get_frame(t_b)
            result = np.zeros_like(frame_a)
            if direction == "left":
                if w - offset > 0:
                    result[:, :w - offset] = frame_a[:, offset:]
                if offset > 0:
                    result[:, w - offset:] = frame_b[:, :offset]
            else:
                if w - offset > 0:
                    result[:, offset:] = frame_a[:, :w - offset]
                if offset > 0:
                    result[:, :offset] = frame_b[:, w - offset:]
            return result
        else:
            t_b = t - (clip_a.duration - duration)
            return clip_b.get_frame(t_b)

    return VideoClip(make_frame, duration=total_duration).with_fps(clip_a.fps or 24)


def apply_fade_to_color(clip_a, clip_b, duration, color=(0, 0, 0)):
    w, h = clip_a.size
    half_dur = duration / 2
    total_duration = clip_a.duration + clip_b.duration - duration
    color_array = np.full((h, w, 3), color, dtype=np.uint8)

    def make_frame(t):
        if t < clip_a.duration - duration:
            return clip_a.get_frame(t)
        elif t < clip_a.duration - half_dur:
            progress = (t - (clip_a.duration - duration)) / half_dur
            progress = min(1.0, max(0.0, progress))
            frame_a = clip_a.get_frame(t)
            return (frame_a * (1 - progress) + color_array * progress).astype(np.uint8)
        elif t < clip_a.duration:
            progress = (t - (clip_a.duration - half_dur)) / half_dur
            progress = min(1.0, max(0.0, progress))
            t_b = t - (clip_a.duration - duration)
            frame_b = clip_b.get_frame(t_b)
            return (color_array * (1 - progress) + frame_b * progress).astype(np.uint8)
        else:
            t_b = t - (clip_a.duration - duration)
            return clip_b.get_frame(t_b)

    return VideoClip(make_frame, duration=total_duration).with_fps(clip_a.fps or 24)


def apply_crossfade(clip_a, clip_b, duration):
    w, h = clip_a.size
    total_duration = clip_a.duration + clip_b.duration - duration

    def make_frame(t):
        if t < clip_a.duration - duration:
            return clip_a.get_frame(t)
        elif t < clip_a.duration:
            progress = (t - (clip_a.duration - duration)) / duration
            progress = min(1.0, max(0.0, progress))
            frame_a = clip_a.get_frame(t)
            t_b = t - (clip_a.duration - duration)
            frame_b = clip_b.get_frame(t_b)
            return (frame_a * (1 - progress) + frame_b * progress).astype(np.uint8)
        else:
            t_b = t - (clip_a.duration - duration)
            return clip_b.get_frame(t_b)

    return VideoClip(make_frame, duration=total_duration).with_fps(clip_a.fps or 24)


def apply_transition(clip_a, clip_b, transition_type, duration=1.0):
    if transition_type == "random":
        transition_type = get_random_transition()

    if transition_type == "crossfade":
        return apply_crossfade(clip_a, clip_b, duration)
    elif transition_type == "slide_left":
        return apply_slide(clip_a, clip_b, duration, direction="left")
    elif transition_type == "slide_right":
        return apply_slide(clip_a, clip_b, duration, direction="right")
    elif transition_type == "fade_black":
        return apply_fade_to_color(clip_a, clip_b, duration, color=(0, 0, 0))
    elif transition_type == "fade_white":
        return apply_fade_to_color(clip_a, clip_b, duration, color=(255, 255, 255))
    elif transition_type == "none":
        return concatenate_videoclips([clip_a, clip_b])
    else:
        return concatenate_videoclips([clip_a, clip_b])


def build_sequence_with_transitions(clips, config):
    if not clips:
        raise ValueError("No clips to build sequence from.")
    if len(clips) == 1:
        return clips[0]

    trans_duration = config.get("transitions", {}).get("duration", 1.0)
    result = clips[0]

    for i in range(1, len(clips)):
        clip_config = config["clips"][i]
        transition_type = clip_config.get("transition", "random")
        effective_duration = min(trans_duration, result.duration * 0.4, clips[i].duration * 0.4)
        print(f"  [Transition {i}/{len(clips) - 1}] {transition_type} ({effective_duration:.1f}s)")
        result = apply_transition(result, clips[i], transition_type, effective_duration)

    return result
