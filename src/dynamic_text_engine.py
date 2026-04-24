"""
Dynamic Text Engine Module
Handles dynamic, word-level highlighted text overlays (Reels/Shorts style).
"""

import numpy as np
import os
from PIL import Image, ImageDraw, ImageFont
from moviepy import VideoClip, CompositeVideoClip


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
    """Load a font from assets/fonts, falling back to system fonts."""
    # Ensure absolute pathing for the font
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    font_path = os.path.join(base_dir, "assets", "fonts", font_name)
    
    # Try to enforce RAQM for complex text rendering (Bengali ligatures)
    try:
        layout = ImageFont.LAYOUT_RAQM
    except AttributeError:
        try:
            layout = ImageFont.Layout.RAQM
        except AttributeError:
            layout = None

    try:
        return ImageFont.truetype(font_path, font_size, layout_engine=layout)
    except (OSError, IOError):
        for fallback in ["/System/Library/Fonts/Helvetica.ttc",
                         "/System/Library/Fonts/Arial.ttf",
                         os.path.join(base_dir, "assets", "fonts", "SolaimanLipi.ttf"),
                         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
            try:
                return ImageFont.truetype(fallback, font_size, layout_engine=layout)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()


def _get_active_chunk(text_chunks, current_time):
    """Find which chunk should be displayed at the current time."""
    for chunk in text_chunks:
        if chunk["start"] <= current_time < chunk["end"]:
            return chunk
    return None


def _get_active_word_index(words, current_time):
    """Find which word in the chunk is currently being spoken."""
    for i, word in enumerate(words):
        if word["start"] <= current_time < word["end"]:
            return i
    return -1


def _render_highlighted_frame(chunk, active_word_idx, video_size, dt_config):
    """Render a single frame with the text chunk and highlighted active word."""
    video_w, video_h = video_size
    font = _get_font(dt_config.get("font", "Arial.ttf"), dt_config.get("font_size", 55))
    padding_x = dt_config.get("padding_x", 40)
    padding_y = dt_config.get("padding_y", 20)
    radius = dt_config.get("border_radius", 15)

    # Temporary image to measure text metrics
    temp_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    temp_draw = ImageDraw.Draw(temp_img)

    words = chunk["words"]
    word_widths = []
    word_height = 0
    space_width = temp_draw.textlength(" ", font=font)

    # Measure each word
    for word_obj in words:
        w_text = word_obj["word"]
        bbox = temp_draw.textbbox((0, 0), w_text, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        word_widths.append(w)
        if h > word_height:
            word_height = h

    # Calculate total box size
    total_text_width = sum(word_widths) + (len(words) - 1) * space_width
    box_w = total_text_width + padding_x * 2
    box_h = word_height + padding_y * 2
    box_x = (video_w - box_w) // 2

    # Determine vertical position
    position = dt_config.get("position", "center")
    y_offset = dt_config.get("y_offset", 200)  # Default pushed slightly down from center
    
    if position == "top":
        box_y = 60 + y_offset
    elif position == "center":
        box_y = (video_h - box_h) // 2 + y_offset
    else:  # bottom
        box_y = video_h - box_h - 60 + y_offset

    # Create transparent overlay and draw background box
    overlay = Image.new("RGBA", (video_w, video_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bg_rgba = _parse_rgba(dt_config.get("bg_color", "rgba(0,0,0,0.6)"))
    draw.rounded_rectangle(
        [(box_x, box_y), (box_x + box_w, box_y + box_h)],
        radius=radius, fill=bg_rgba
    )

    # Colors
    text_rgba = _parse_rgba(dt_config.get("text_color", "white"))
    highlight_rgba = _parse_rgba(dt_config.get("highlight_color", "yellow"))

    # Draw words
    current_x = box_x + padding_x
    text_y = box_y + padding_y

    for i, word_obj in enumerate(words):
        color = highlight_rgba if i == active_word_idx else text_rgba
        w_text = word_obj["word"]
        draw.text((current_x, text_y), w_text, font=font, fill=color)
        current_x += word_widths[i] + space_width

    return np.array(overlay)


def create_dynamic_text_clip(clip_config, video_size, dt_config):
    """Create a MoviePy VideoClip with dynamic highlighted text."""
    text_chunks = clip_config.get("text_chunks", [])
    if not text_chunks:
        return None

    duration = clip_config.get("duration", 0)

    # Frame generator function
    def make_frame(t):
        chunk = _get_active_chunk(text_chunks, t)
        if chunk is None:
            # Return fully transparent frame if no chunk is active
            return np.zeros((video_size[1], video_size[0], 4), dtype=np.uint8)

        active_word_idx = _get_active_word_index(chunk["words"], t)
        return _render_highlighted_frame(chunk, active_word_idx, video_size, dt_config)

    # Split into RGB and Alpha for MoviePy
    def color_frame(t):
        return make_frame(t)[:, :, :3]

    def alpha_frame(t):
        return make_frame(t)[:, :, 3] / 255.0

    # Create clips and apply mask
    rgb_clip = VideoClip(color_frame, duration=duration)
    alpha_clip = VideoClip(alpha_frame, duration=duration, is_mask=True)
    return rgb_clip.with_mask(alpha_clip)


def apply_dynamic_text(clips, config):
    """
    Process all clips and apply dynamic text overlay where configured.
    """
    dt_config = config.get("dynamic_text", {})
    if not dt_config.get("enabled", False):
        return clips

    result = []
    for i, clip in enumerate(clips):
        clip_config = config["clips"][i] if i < len(config["clips"]) else {}
        if "text_chunks" in clip_config:
            print(f"  [Dynamic Text] Rendering text overlay for Clip {i + 1}...")
            dt_clip = create_dynamic_text_clip(clip_config, clip.size, dt_config)
            if dt_clip is not None:
                clip = CompositeVideoClip([clip, dt_clip], size=clip.size)
        result.append(clip)

    return result
