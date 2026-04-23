"""
Subtitle Engine Module
Handles text overlay and subtitle rendering on video clips.
Only adds subtitles when configured in the config file.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, CompositeVideoClip


def _parse_rgba(color_str):
    """Parse rgba color string to tuple."""
    if color_str.startswith("rgba("):
        parts = color_str[5:-1].split(",")
        return tuple(int(p.strip()) if i < 3 else int(float(p.strip()) * 255) for i, p in enumerate(parts))
    color_map = {
        "black": (0, 0, 0, 255), "white": (255, 255, 255, 255),
        "red": (255, 0, 0, 255), "yellow": (255, 255, 0, 255),
        "green": (0, 255, 0, 255), "blue": (0, 0, 255, 255),
    }
    return color_map.get(color_str.lower(), (255, 255, 255, 255))


def _get_font(font_name, font_size):
    """Load a font, falling back to default if not found."""
    try:
        return ImageFont.truetype(font_name, font_size)
    except (OSError, IOError):
        for fallback in ["/System/Library/Fonts/Helvetica.ttc",
                         "/System/Library/Fonts/Arial.ttf",
                         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
            try:
                return ImageFont.truetype(fallback, font_size)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()


def create_subtitle_image(text, video_size, subtitle_config, global_config):
    """
    Create a subtitle overlay image with background box.

    Args:
        text: Subtitle text string.
        video_size: Tuple of (width, height) of the video.
        subtitle_config: Per-clip subtitle config dict.
        global_config: Global subtitles config dict.

    Returns:
        numpy.ndarray: RGBA image array with the subtitle rendered.
    """
    video_w, video_h = video_size

    # Merge per-clip config with global defaults
    font_name = subtitle_config.get("font", global_config.get("default_font", "Arial"))
    font_size = subtitle_config.get("font_size", global_config.get("default_font_size", 36))
    text_color = subtitle_config.get("color", global_config.get("default_color", "white"))
    bg_color = subtitle_config.get("bg_color", global_config.get("default_bg_color", "rgba(0,0,0,0.6)"))
    position = subtitle_config.get("position", global_config.get("default_position", "bottom"))

    font = _get_font(font_name, font_size)
    padding_x, padding_y = 30, 15
    margin = 40

    # Create temp image to measure text
    temp_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    temp_draw = ImageDraw.Draw(temp_img)
    bbox = temp_draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    # Create full-size transparent overlay
    overlay = Image.new("RGBA", (video_w, video_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Calculate background box
    box_w = text_w + padding_x * 2
    box_h = text_h + padding_y * 2
    box_x = (video_w - box_w) // 2

    if position == "top":
        box_y = margin
    elif position == "center":
        box_y = (video_h - box_h) // 2
    else:  # bottom
        box_y = video_h - box_h - margin

    # Draw background box
    bg_rgba = _parse_rgba(bg_color)
    draw.rounded_rectangle(
        [(box_x, box_y), (box_x + box_w, box_y + box_h)],
        radius=10, fill=bg_rgba
    )

    # Draw text
    text_rgba = _parse_rgba(text_color)
    text_x = box_x + padding_x
    text_y = box_y + padding_y
    draw.text((text_x, text_y), text, font=font, fill=text_rgba)

    return np.array(overlay)


def overlay_subtitle(video_clip, subtitle_config, global_config):
    """
    Overlay subtitle text on a video clip.

    Args:
        video_clip: MoviePy VideoClip to add subtitle to.
        subtitle_config: Per-clip subtitle configuration.
        global_config: Global subtitles configuration.

    Returns:
        VideoClip: Clip with subtitle overlay.
    """
    text = subtitle_config.get("text", "")
    if not text.strip():
        return video_clip

    video_size = video_clip.size
    sub_img = create_subtitle_image(text, video_size, subtitle_config, global_config)

    sub_clip = (
        ImageClip(sub_img, is_mask=False, transparent=True)
        .with_duration(video_clip.duration)
        .with_position((0, 0))
    )

    return CompositeVideoClip([video_clip, sub_clip], size=video_size)


def process_subtitles(clips, config):
    """
    Process all clips and add subtitles where configured.

    Args:
        clips: List of MoviePy video clips.
        config: Validated configuration dictionary.

    Returns:
        list: List of clips, some with subtitle overlays.
    """
    subtitles_config = config.get("subtitles", {})
    if not subtitles_config.get("enabled", False):
        return clips

    result = []
    for i, clip in enumerate(clips):
        clip_config = config["clips"][i] if i < len(config["clips"]) else {}
        if "subtitle" in clip_config:
            print(f"  [Subtitle {i + 1}] Adding: \"{clip_config['subtitle'].get('text', '')}\"")
            clip = overlay_subtitle(clip, clip_config["subtitle"], subtitles_config)
        result.append(clip)

    return result
