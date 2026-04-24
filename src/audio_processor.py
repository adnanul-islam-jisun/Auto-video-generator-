"""
Audio Processor Module
Handles voiceover loading, background music, and audio ducking.
"""

import numpy as np
from moviepy import AudioFileClip, CompositeAudioClip, concatenate_audioclips, AudioClip
import os


def load_voiceovers(config):
    """
    Load and concatenate voiceover files from all clips.

    Args:
        config: Validated configuration dictionary.

    Returns:
        tuple: (AudioClip or None, list of individual durations)
    """
    audio_clips = []
    durations = []

    for i, clip_config in enumerate(config.get("clips", [])):
        if "voiceover" not in clip_config:
            # Create silence for clips without voiceover
            dur = clip_config.get("duration", 5.0)
            silence = AudioClip(lambda t: np.array([0.0, 0.0]), duration=dur, fps=44100)
            audio_clips.append(silence)
            durations.append(dur)
            continue

        vo_path = clip_config["voiceover"]
        if not os.path.exists(vo_path):
            print(f"  [Warning] Voiceover not found: {vo_path}, using silence")
            dur = clip_config.get("duration", 5.0)
            silence = AudioClip(lambda t: np.array([0.0, 0.0]), duration=dur, fps=44100)
            audio_clips.append(silence)
            durations.append(dur)
            continue

        print(f"  [Audio {i + 1}] Loading voiceover: {os.path.basename(vo_path)}")
        vo_clip = AudioFileClip(vo_path)
        audio_clips.append(vo_clip)
        durations.append(vo_clip.duration)

    if not audio_clips:
        return None, []

    combined = concatenate_audioclips(audio_clips)
    return combined, durations


def load_background_music(config, total_duration):
    """
    Load background music and loop/trim to match video duration.

    Args:
        config: Validated configuration dictionary.
        total_duration: Total video duration in seconds.

    Returns:
        AudioClip or None: Background music clip.
    """
    bg_config = config.get("background_music", {})
    if "file" not in bg_config:
        return None

    music_path = bg_config["file"]
    if not os.path.exists(music_path):
        print(f"  [Warning] Background music not found: {music_path}")
        return None

    volume = bg_config.get("volume", 0.3)
    print(f"  [Music] Loading: {os.path.basename(music_path)} (volume: {volume})")

    music = AudioFileClip(music_path)

    # Loop if music is shorter than video
    if music.duration < total_duration:
        loops_needed = int(np.ceil(total_duration / music.duration))
        music = concatenate_audioclips([music] * loops_needed)

    # Trim to match video duration
    music = music.subclipped(0, total_duration)

    # Apply volume
    music = music.with_volume_scaled(volume)

    return music


def apply_audio_ducking(music, voiceover, duck_volume=0.08, fade_ms=300):
    """
    Apply audio ducking: lower music volume when voiceover is active.

    Args:
        music: Background music AudioClip.
        voiceover: Voiceover AudioClip.
        duck_volume: Volume multiplier when ducking (0.0-1.0).
        fade_ms: Fade duration in milliseconds for smooth transitions.

    Returns:
        AudioClip: Music clip with ducking applied.
    """
    if music is None or voiceover is None:
        return music

    duration = min(music.duration, voiceover.duration)
    sample_rate = 44100
    fade_samples = int(fade_ms * sample_rate / 1000)

    def detect_voice_activity(t):
        """Simple voice activity detection based on amplitude."""
        try:
            frame = voiceover.get_frame(t)
            amplitude = np.abs(frame).mean()
            return amplitude > 0.005  # Threshold for voice detection
        except Exception:
            return False

    def ducked_frame(t):
        frame = music.get_frame(t)
        is_voice = detect_voice_activity(t)

        if is_voice:
            return frame * duck_volume
        return frame

    ducked = AudioClip(ducked_frame, duration=music.duration, fps=44100)
    return ducked


def compose_audio(voiceover, music, config):
    """
    Compose final audio by combining voiceover and background music.

    Args:
        voiceover: Voiceover AudioClip (or None).
        music: Background music AudioClip (or None).
        config: Configuration dictionary.

    Returns:
        AudioClip or None: Composed audio clip.
    """
    if voiceover is None and music is None:
        return None

    if music is not None and voiceover is not None:
        duck_vol = config.get("background_music", {}).get("duck_volume", 0.08)
        
        # If duck_volume is 1.0, it means no ducking, so we can skip the expensive processing
        if abs(duck_vol - 1.0) < 0.01:
            return CompositeAudioClip([music, voiceover])
            
        print("  [Audio] Applying audio ducking...")
        ducked_music = apply_audio_ducking(music, voiceover, duck_volume=duck_vol)
        return CompositeAudioClip([ducked_music, voiceover])

    if voiceover is not None:
        return voiceover

    return music
