"""
Renderer Module
Handles final video encoding and export using FFmpeg.
"""

import os
import time


def render_video(composed_clip, config):
    """
    Render the composed video to an MP4 file.

    Args:
        composed_clip: Final composed MoviePy VideoClip.
        config: Validated configuration dictionary.

    Returns:
        str: Path to the rendered output file.
    """
    output_path = config["output"]["filename"]
    fps = config["output"]["fps"]

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    print(f"\n{'=' * 50}")
    print(f"  RENDERING VIDEO")
    print(f"{'=' * 50}")
    print(f"  Output    : {output_path}")
    print(f"  Resolution: {composed_clip.size[0]}x{composed_clip.size[1]}")
    print(f"  FPS       : {fps}")
    print(f"  Duration  : {composed_clip.duration:.1f}s")
    print(f"{'=' * 50}")
    print()

    start_time = time.time()

    # Render with FFmpeg
    composed_clip.write_videofile(
        output_path,
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        bitrate="8000k",
        audio_bitrate="192k",
        preset="medium",
        threads=4,
        logger="bar",  # Shows progress bar
    )

    elapsed = time.time() - start_time

    # Get file size
    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)

    print(f"\n{'=' * 50}")
    print(f"  RENDER COMPLETE")
    print(f"{'=' * 50}")
    print(f"  File     : {output_path}")
    print(f"  Size     : {file_size_mb:.1f} MB")
    print(f"  Time     : {elapsed:.1f}s")
    print(f"{'=' * 50}")

    return output_path
