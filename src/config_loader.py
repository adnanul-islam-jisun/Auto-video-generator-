"""
Config Loader Module
Loads, validates, and provides defaults for video configuration files.
"""

import json
import os
import sys


# Default values for configuration
DEFAULTS = {
    "output": {
        "resolution": [1920, 1080],
        "fps": 24,
        "filename": "final_video.mp4",
    },
    "transitions": {
        "duration": 1.0,
        "available_types": [
            "crossfade",
            "slide_left",
            "slide_right",
            "fade_black",
            "fade_white",
        ],
    },
    "clip_defaults": {
        "duration": 5.0,
        "transition": "random",
    },
    "dynamic_text": {
        "enabled": False,
        "font": "SolaimanLipi.ttf",
        "font_size": 55,
        "text_color": "white",
        "highlight_color": "yellow",
        "bg_color": "rgba(0,0,0,0.6)",
        "position": "center",
        "padding_x": 40,
        "padding_y": 20,
        "border_radius": 15,
    },
    "watermark": {
        "enabled": False,
        "position": "top_right",
        "opacity": 0.7,
        "size": 100,
        "margin": 20,
    },
}

# Valid positions for watermark placement
VALID_WATERMARK_POSITIONS = [
    "top_left",
    "top_right",
    "bottom_left",
    "bottom_right",
    "center",
]

# Valid positions for dynamic text
VALID_DYNAMIC_TEXT_POSITIONS = ["top", "center", "bottom"]

# Valid transition types
VALID_TRANSITIONS = [
    "crossfade",
    "slide_left",
    "slide_right",
    "fade_black",
    "fade_white",
    "random",
    "none",
]


def load_config(config_path, base_dir=None):
    """
    Load and validate a video configuration file.

    Args:
        config_path: Path to the JSON config file.
        base_dir: Base directory for resolving relative asset paths.
                  Defaults to the directory containing the config file.

    Returns:
        dict: Validated and normalized configuration dictionary.

    Raises:
        FileNotFoundError: If config file doesn't exist.
        ValueError: If config is invalid.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")

    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(config_path))

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Apply defaults
    config = _apply_defaults(config)

    # Resolve asset paths
    config = _resolve_paths(config, base_dir)

    # Validate
    _validate_config(config)

    return config


def _apply_defaults(config):
    """Apply default values to missing configuration fields."""

    # Output defaults
    if "output" not in config:
        config["output"] = {}
    for key, value in DEFAULTS["output"].items():
        config["output"].setdefault(key, value)

    # Transitions defaults
    if "transitions" not in config:
        config["transitions"] = {}
    for key, value in DEFAULTS["transitions"].items():
        config["transitions"].setdefault(key, value)

    # Dynamic text defaults
    if "dynamic_text" not in config:
        config["dynamic_text"] = dict(DEFAULTS["dynamic_text"])
    else:
        for key, value in DEFAULTS["dynamic_text"].items():
            config["dynamic_text"].setdefault(key, value)

    # Watermark defaults
    if "watermark" not in config:
        config["watermark"] = dict(DEFAULTS["watermark"])
    else:
        for key, value in DEFAULTS["watermark"].items():
            config["watermark"].setdefault(key, value)

    # Clip defaults
    if "clips" not in config:
        config["clips"] = []

    for clip in config["clips"]:
        clip.setdefault("duration", DEFAULTS["clip_defaults"]["duration"])
        clip.setdefault("transition", DEFAULTS["clip_defaults"]["transition"])

    return config


def _resolve_paths(config, base_dir):
    """Resolve relative asset paths to absolute paths."""

    images_dir = os.path.join(base_dir, "assets", "images")
    voiceovers_dir = os.path.join(base_dir, "assets", "voiceovers")
    music_dir = os.path.join(base_dir, "assets", "music")
    watermark_dir = os.path.join(base_dir, "assets", "watermark")
    output_dir = os.path.join(base_dir, "output")

    # Resolve clip asset paths
    for clip in config.get("clips", []):
        if "image" in clip and not os.path.isabs(clip["image"]):
            clip["image"] = os.path.join(images_dir, clip["image"])

        if "voiceover" in clip and not os.path.isabs(clip["voiceover"]):
            clip["voiceover"] = os.path.join(voiceovers_dir, clip["voiceover"])

    # Resolve background music path
    if "background_music" in config and "file" in config["background_music"]:
        music_file = config["background_music"]["file"]
        if not os.path.isabs(music_file):
            config["background_music"]["file"] = os.path.join(music_dir, music_file)

    # Resolve watermark path
    if config.get("watermark", {}).get("file"):
        wm_file = config["watermark"]["file"]
        if not os.path.isabs(wm_file):
            config["watermark"]["file"] = os.path.join(watermark_dir, wm_file)

    # Resolve output path
    output_filename = config["output"]["filename"]
    if not os.path.isabs(output_filename):
        config["output"]["filename"] = os.path.join(output_dir, output_filename)

    return config


def _validate_config(config):
    """Validate configuration values and check file existence."""

    errors = []

    # --- Validate output ---
    resolution = config["output"].get("resolution", [])
    if len(resolution) != 2 or not all(isinstance(r, int) and r > 0 for r in resolution):
        errors.append(f"Invalid resolution: {resolution}. Must be [width, height] with positive integers.")

    fps = config["output"].get("fps", 0)
    if not isinstance(fps, (int, float)) or fps <= 0:
        errors.append(f"Invalid FPS: {fps}. Must be a positive number.")

    # --- Validate clips ---
    if not config.get("clips"):
        errors.append("No clips defined. At least one clip is required.")

    for i, clip in enumerate(config.get("clips", [])):
        clip_label = f"Clip {i + 1}"

        # Image is required
        if "image" not in clip:
            errors.append(f"{clip_label}: 'image' field is required.")
        elif not os.path.exists(clip["image"]):
            errors.append(f"{clip_label}: Image not found: {clip['image']}")

        # Voiceover is optional but must exist if specified
        if "voiceover" in clip and not os.path.exists(clip["voiceover"]):
            errors.append(f"{clip_label}: Voiceover not found: {clip['voiceover']}")

        # Duration validation
        duration = clip.get("duration", 5.0)
        if not isinstance(duration, (int, float)) or duration <= 0:
            errors.append(f"{clip_label}: Invalid duration: {duration}")

        # Transition validation
        transition = clip.get("transition", "random")
        if transition not in VALID_TRANSITIONS:
            errors.append(
                f"{clip_label}: Invalid transition '{transition}'. "
                f"Valid options: {VALID_TRANSITIONS}"
            )

        # Dynamic text chunks validation
        if "text_chunks" in clip:
            for j, chunk in enumerate(clip["text_chunks"]):
                chunk_label = f"{clip_label} -> Chunk {j+1}"
                if "start" not in chunk or "end" not in chunk:
                    errors.append(f"{chunk_label}: 'start' and 'end' are required.")
                elif chunk["start"] >= chunk["end"]:
                    errors.append(f"{chunk_label}: 'start' must be less than 'end'.")
                
                if "words" not in chunk or not isinstance(chunk["words"], list):
                    errors.append(f"{chunk_label}: 'words' must be a list.")
                else:
                    for k, word in enumerate(chunk["words"]):
                        word_label = f"{chunk_label} -> Word {k+1}"
                        if "word" not in word or "start" not in word or "end" not in word:
                            errors.append(f"{word_label}: 'word', 'start', and 'end' are required.")
                        elif word["start"] >= word["end"]:
                            errors.append(f"{word_label}: 'start' must be less than 'end'.")

    # --- Validate background music ---
    if "background_music" in config:
        bg = config["background_music"]
        if "file" in bg and not os.path.exists(bg["file"]):
            errors.append(f"Background music not found: {bg['file']}")
        volume = bg.get("volume", 0.3)
        if not (0.0 <= volume <= 1.0):
            errors.append(f"Background music volume must be 0.0-1.0, got: {volume}")

    # --- Validate watermark ---
    if config.get("watermark", {}).get("enabled"):
        wm = config["watermark"]
        if "file" not in wm:
            errors.append("Watermark enabled but no 'file' specified.")
        elif not os.path.exists(wm["file"]):
            errors.append(f"Watermark file not found: {wm['file']}")

        pos = wm.get("position", "top_right")
        if pos not in VALID_WATERMARK_POSITIONS:
            errors.append(
                f"Invalid watermark position '{pos}'. "
                f"Valid: {VALID_WATERMARK_POSITIONS}"
            )

        opacity = wm.get("opacity", 0.7)
        if not (0.0 <= opacity <= 1.0):
            errors.append(f"Watermark opacity must be 0.0-1.0, got: {opacity}")

    # --- Validate transitions ---
    trans_duration = config["transitions"].get("duration", 1.0)
    if not isinstance(trans_duration, (int, float)) or trans_duration <= 0:
        errors.append(f"Invalid transition duration: {trans_duration}")

    # Report errors
    if errors:
        error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValueError(error_msg)

    return True


def print_config_summary(config):
    """Print a human-readable summary of the configuration."""

    res = config["output"]["resolution"]
    fps = config["output"]["fps"]
    num_clips = len(config.get("clips", []))
    has_music = "background_music" in config and "file" in config["background_music"]
    has_watermark = config.get("watermark", {}).get("enabled", False)
    has_dynamic_text = config.get("dynamic_text", {}).get("enabled", False)

    clips_with_voice = sum(1 for c in config.get("clips", []) if "voiceover" in c)
    total_chunks = sum(len(c.get("text_chunks", [])) for c in config.get("clips", []))

    print("=" * 50)
    print("  VIDEO CONFIGURATION SUMMARY")
    print("=" * 50)
    print(f"  Resolution    : {res[0]}x{res[1]}")
    print(f"  FPS           : {fps}")
    print(f"  Total Clips   : {num_clips}")
    print(f"  With Voiceover: {clips_with_voice}")
    print(f"  Text Chunks   : {total_chunks}")
    print(f"  Background    : {'Yes' if has_music else 'No'}")
    print(f"  Watermark     : {'Yes' if has_watermark else 'No'}")
    print(f"  Dynamic Text  : {'Enabled' if has_dynamic_text else 'Disabled'}")
    print(f"  Output        : {config['output']['filename']}")
    print("=" * 50)
