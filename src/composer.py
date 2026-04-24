"""
Composer Module
Orchestrates final video composition by layering images, transitions,
subtitles, audio, and watermark.
"""

import os
import numpy as np
from PIL import Image
from moviepy import ImageClip, CompositeVideoClip

from .image_processor import create_image_clips
from .transitions import build_sequence_with_transitions
from .dynamic_text_engine import apply_dynamic_text
from .audio_processor import load_voiceovers, load_background_music, compose_audio


def load_watermark(config):
    """
    Load and prepare watermark/logo image.

    Args:
        config: Validated configuration dictionary.

    Returns:
        ImageClip or None: Watermark clip with opacity applied.
    """
    wm_config = config.get("watermark", {})
    if not wm_config.get("enabled", False):
        return None

    wm_path = wm_config.get("file", "")
    if not os.path.exists(wm_path):
        print(f"  [Warning] Watermark file not found: {wm_path}")
        return None

    print(f"  [Watermark] Loading: {os.path.basename(wm_path)}")

    # Load watermark image
    wm_img = Image.open(wm_path).convert("RGBA")

    # Resize watermark
    target_width = wm_config.get("size", 100)
    aspect = wm_img.height / wm_img.width
    target_height = int(target_width * aspect)
    wm_img = wm_img.resize((target_width, target_height), Image.LANCZOS)

    # Apply opacity
    opacity = wm_config.get("opacity", 0.7)
    r, g, b, a = wm_img.split()
    a = a.point(lambda x: int(x * opacity))
    wm_img = Image.merge("RGBA", (r, g, b, a))

    return wm_img, wm_config


def position_watermark(wm_img, wm_config, video_size):
    """
    Calculate watermark position coordinates.

    Args:
        wm_img: PIL RGBA Image of the watermark.
        wm_config: Watermark configuration dict.
        video_size: Tuple (width, height) of the video.

    Returns:
        tuple: (x, y) position for the watermark.
    """
    video_w, video_h = video_size
    wm_w, wm_h = wm_img.size
    margin = wm_config.get("margin", 20)
    position = wm_config.get("position", "top_right")

    positions = {
        "top_left": (margin, margin),
        "top_right": (video_w - wm_w - margin, margin),
        "bottom_left": (margin, video_h - wm_h - margin),
        "bottom_right": (video_w - wm_w - margin, video_h - wm_h - margin),
        "center": ((video_w - wm_w) // 2, (video_h - wm_h) // 2),
    }

    return positions.get(position, positions["top_right"])


def apply_watermark(video_clip, config):
    """
    Apply watermark overlay to the video.

    Args:
        video_clip: MoviePy VideoClip.
        config: Validated configuration dictionary.

    Returns:
        VideoClip: Video with watermark overlay.
    """
    result = load_watermark(config)
    if result is None:
        return video_clip

    wm_img, wm_config = result
    video_size = video_clip.size
    pos = position_watermark(wm_img, wm_config, video_size)

    # Composite watermark onto each frame
    wm_array = np.array(wm_img)
    wm_h, wm_w = wm_array.shape[:2]
    x, y = pos

    # Extract alpha channel for blending
    alpha = wm_array[:, :, 3:4] / 255.0
    wm_rgb = wm_array[:, :, :3]

    def frame_with_watermark(t):
        frame = video_clip.get_frame(t).copy()
        # Ensure we don't go out of bounds
        fh, fw = frame.shape[:2]
        y1, y2 = max(0, y), min(fh, y + wm_h)
        x1, x2 = max(0, x), min(fw, x + wm_w)
        wy1, wy2 = max(0, -y), wm_h - max(0, (y + wm_h) - fh)
        wx1, wx2 = max(0, -x), wm_w - max(0, (x + wm_w) - fw)

        if y2 > y1 and x2 > x1:
            region = frame[y1:y2, x1:x2].astype(np.float64)
            wm_region = wm_rgb[wy1:wy2, wx1:wx2].astype(np.float64)
            a_region = alpha[wy1:wy2, wx1:wx2]
            blended = region * (1 - a_region) + wm_region * a_region
            frame[y1:y2, x1:x2] = blended.astype(np.uint8)

        return frame

    from moviepy import VideoClip
    return VideoClip(frame_with_watermark, duration=video_clip.duration).with_fps(
        video_clip.fps or 24
    )


def compose_video(config):
    """
    Main composition function. Orchestrates the full video creation pipeline.

    Pipeline:
    1. Create image clips
    2. Apply transitions
    3. Add subtitles (if configured)
    4. Process audio (voiceover + music with ducking)
    5. Apply watermark (if enabled)
    6. Combine all layers

    Args:
        config: Validated configuration dictionary.

    Returns:
        VideoClip: Final composed video ready for rendering.
    """
    print("\n[Phase 1/5] Creating image clips...")
    clips = create_image_clips(config, apply_kb=True)

    print("\n[Phase 2/5] Adding dynamic text...")
    clips = apply_dynamic_text(clips, config)

    print("\n[Phase 3/5] Applying transitions...")
    video = build_sequence_with_transitions(clips, config)

    print("\n[Phase 4/5] Processing audio...")
    voiceover, vo_durations = load_voiceovers(config)
    music = load_background_music(config, video.duration)
    final_audio = compose_audio(voiceover, music, config)

    if final_audio is not None:
        # Trim audio to match video duration
        if final_audio.duration > video.duration:
            final_audio = final_audio.subclipped(0, video.duration)
        video = video.with_audio(final_audio)

    print("\n[Phase 5/5] Applying watermark...")
    video = apply_watermark(video, config)

    print(f"\n  Final video duration: {video.duration:.1f}s")
    return video
