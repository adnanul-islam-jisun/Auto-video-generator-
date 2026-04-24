#!/usr/bin/env python3
from __future__ import annotations
"""
Professional Video Config Generator
====================================
This script is the TIMING ENGINE for the Auto Video Create pipeline.
It lives inside the Antigravity skill folder and is called by the AI agent.

Location: .agents/skills/generate_video_config/scripts/generate_config.py

It takes two inputs (from the project root):
  1. voice_details.json  — Word-level timestamps from Google Speech API / Gemini
  2. image_mapping.json  — AI-generated semantic mapping (which image goes with which words)

And produces:
  video_config.json — The complete, schema-compliant configuration file

Usage (from project root):
  python3 .agents/skills/generate_video_config/scripts/generate_config.py

The AI agent (Antigravity) handles the CREATIVE decisions (which image matches which sentence).
This script handles the MATH (precise word-level relative timing calculations).
"""

import json
import os
import sys


def get_project_root() -> str:
    """
    Determine the project root directory.
    This script lives at: <project_root>/.agents/skills/generate_video_config/scripts/
    So we go 4 levels up to find the project root.
    But if run from the project root directly, use cwd.
    """
    # Try to find project root by going up from script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Check if we're inside .agents/skills/*/scripts/
    candidate = os.path.normpath(os.path.join(script_dir, '..', '..', '..', '..'))
    if os.path.isfile(os.path.join(candidate, 'voice_details.json')):
        return candidate

    # Fallback: check if we're also inside .agent/skills/*/scripts/
    candidate2 = os.path.normpath(os.path.join(script_dir, '..', '..', '..', '..'))
    if os.path.isfile(os.path.join(candidate2, 'voice_details.json')):
        return candidate2

    # Fallback: use current working directory
    return os.getcwd()


def parse_timestamp(ts_str: str) -> float:
    """Parse a timestamp string like '10.600s' or '0s' into a float."""
    if not ts_str:
        return 0.0
    return float(ts_str.replace('s', ''))


def load_voice_details(path: str) -> list:
    """Load and parse all words from voice_details.json with float timestamps."""
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    words = data['results'][0]['alternatives'][0]['words']

    for w in words:
        w['start'] = parse_timestamp(w.get('startOffset', '0s'))
        w['end'] = parse_timestamp(w.get('endOffset', '0s'))

    return words


def load_image_mapping(path: str) -> list:
    """Load the AI-generated image mapping file."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def discover_images(images_dir: str) -> list:
    """Discover all image files in the images directory."""
    if not os.path.isdir(images_dir):
        return []
    valid_exts = ('.png', '.jpg', '.jpeg', '.webp')
    images = sorted([
        img for img in os.listdir(images_dir)
        if img.lower().endswith(valid_exts)
    ])
    return images


def discover_voiceover(voiceovers_dir: str) -> str | None:
    """Discover the voiceover audio file. Returns filename or None."""
    if not os.path.isdir(voiceovers_dir):
        return None
    valid_exts = ('.m4a', '.mp3', '.wav', '.ogg', '.aac', '.flac')
    for f in os.listdir(voiceovers_dir):
        if f.lower().endswith(valid_exts):
            return f
    return None


def discover_bg_music(music_dir: str) -> str | None:
    """Discover background music file. Returns filename or None."""
    if not os.path.isdir(music_dir):
        return None
    valid_exts = ('.mp3', '.m4a', '.wav', '.ogg', '.aac', '.flac')
    for f in os.listdir(music_dir):
        if f.lower().endswith(valid_exts):
            return f
    return None


def discover_font(fonts_dir: str) -> str:
    """Discover font file. Returns filename, defaults to SolaimanLipi.ttf."""
    if not os.path.isdir(fonts_dir):
        return 'SolaimanLipi.ttf'
    valid_exts = ('.ttf', '.otf')
    for f in os.listdir(fonts_dir):
        if f.lower().endswith(valid_exts):
            return f
    return 'SolaimanLipi.ttf'


def chunk_words(words: list, max_per_chunk: int = 4, punctuation: str = '।?!') -> list:
    """
    Break a list of word dicts into display chunks.
    Each chunk has max_per_chunk words, or splits on punctuation.
    """
    chunks = []
    current_chunk = []

    for w in words:
        current_chunk.append(w)
        # Split on max size or punctuation at end of word
        if len(current_chunk) >= max_per_chunk or w['word'][-1] in punctuation:
            chunk = {
                "start": round(current_chunk[0]['start'], 3),
                "end": round(current_chunk[-1]['end'] + 0.2, 3),  # 0.2s padding
                "words": [
                    {
                        "word": cw['word'],
                        "start": round(cw['start'], 3),
                        "end": round(cw['end'], 3)
                    }
                    for cw in current_chunk
                ]
            }
            chunks.append(chunk)
            current_chunk = []

    # Remaining words
    if current_chunk:
        chunk = {
            "start": round(current_chunk[0]['start'], 3),
            "end": round(current_chunk[-1]['end'] + 0.2, 3),
            "words": [
                {
                    "word": cw['word'],
                    "start": round(cw['start'], 3),
                    "end": round(cw['end'], 3)
                }
                for cw in current_chunk
            ]
        }
        chunks.append(chunk)

    return chunks


def generate_config_from_mapping(words: list, mapping: list, transition_duration: float = 1.0,
                                  voiceover_file: str | None = None,
                                  bg_music_file: str | None = None,
                                  font_file: str = 'SolaimanLipi.ttf') -> dict:
    """
    Generate the full video_config.json from voice details and image mapping.

    Args:
        words: Parsed word list with float start/end times
        mapping: List of clip dicts with image, word_start_index, word_end_index, transition
        transition_duration: Overlap duration between clips in seconds
        voiceover_file: Discovered voiceover filename or None
        bg_music_file: Discovered background music filename or None
        font_file: Discovered font filename
    """
    T = transition_duration
    num_clips = len(mapping)
    clips = []
    current_global_time = 0.0

    # Calculate the total audio duration from last word
    total_audio_duration = words[-1]['end'] if words else 0.0

    for i, clip_map in enumerate(mapping):
        # Extract words for this clip
        w_start = clip_map['word_start_index']
        w_end = clip_map['word_end_index']
        clip_words = words[w_start:w_end + 1]

        if not clip_words:
            continue

        # Calculate clip timing
        if i == 0:
            clip_start_global = 0.0
        else:
            clip_start_global = current_global_time

        last_word_end = clip_words[-1]['end']

        if i < num_clips - 1:
            # Next clip's first word
            next_start_idx = mapping[i + 1]['word_start_index']
            next_group_start = words[next_start_idx]['start']
            # Split point between clips
            mid_point = (last_word_end + next_group_start) / 2.0
            clip_end_global = mid_point + T / 2.0
        else:
            # Last clip — pad to at least cover the audio
            clip_end_global = max(last_word_end + 1.0, total_audio_duration + 0.5)

        clip_duration = clip_end_global - clip_start_global

        # Convert word timings to be RELATIVE to clip start
        relative_words = []
        for w in clip_words:
            relative_words.append({
                'word': w['word'],
                'start': round(w['start'] - clip_start_global, 3),
                'end': round(w['end'] - clip_start_global, 3)
            })

        # Create display chunks
        chunks = chunk_words(relative_words)

        # Build clip config
        clip_config = {
            "image": clip_map['image'],
            "duration": round(clip_duration, 2),
            "transition": clip_map.get('transition', 'crossfade') if i < num_clips - 1 else "none",
            "text_chunks": chunks
        }

        # Only first clip gets the voiceover reference
        if i == 0 and voiceover_file:
            clip_config["voiceover"] = voiceover_file

        clips.append(clip_config)

        # Next clip starts T seconds before this clip ends (transition overlap)
        current_global_time = clip_end_global - T

    # Build the full config
    config = {
        "output": {
            "resolution": [1080, 1920],
            "fps": 24,
            "filename": "output/final_video.mp4"
        },
        "dynamic_text": {
            "enabled": True,
            "font": font_file,
            "font_size": 80,
            "text_color": "white",
            "highlight_color": "yellow",
            "bg_color": "rgba(0,0,0,0.6)",
            "position": "center",
            "y_offset": 250,
            "padding_x": 40,
            "padding_y": 20,
            "border_radius": 15
        },
        "watermark": {
            "enabled": False,
            "file": "logo.png",
            "position": "top_right",
            "opacity": 0.8,
            "size": 150,
            "margin": 20
        },
        "clips": clips
    }

    # Add background music if found
    if bg_music_file:
        config["background_music"] = {
            "file": bg_music_file,
            "volume": 0.15,
            "duck_volume": 1.0
        }

    return config


def generate_config_auto(words: list, images: list, transition_duration: float = 1.0,
                         voiceover_file: str | None = None,
                         bg_music_file: str | None = None,
                         font_file: str = 'SolaimanLipi.ttf') -> dict:
    """
    Fallback: Auto-generate config when no image_mapping.json exists.
    Distributes words evenly across images (no semantic matching).
    This is a LAST RESORT — the AI should always create image_mapping.json first.
    """
    num_clips = len(images)
    total_words = len(words)

    # Find natural sentence boundaries
    splits = []
    for i, w in enumerate(words):
        if w['word'][-1] in ('।', '?', '.', '!'):
            splits.append(i)

    # If not enough splits, add midpoint splits for longest segments
    while len(splits) < num_clips - 1:
        ext = [-1] + sorted(set(splits))
        if ext[-1] != total_words - 1:
            ext.append(total_words - 1)

        longest_len = 0
        best_split = -1
        for j in range(len(ext) - 1):
            seg_len = ext[j + 1] - ext[j]
            if seg_len > longest_len:
                longest_len = seg_len
                best_split = ext[j] + seg_len // 2

        if best_split != -1 and best_split not in splits:
            splits.append(best_split)
        else:
            break

    splits = sorted(set(splits))

    # Ensure we have the right number of end points
    if splits and splits[-1] != total_words - 1:
        if len(splits) >= num_clips:
            splits[-1] = total_words - 1
        else:
            splits.append(total_words - 1)

    # Take only num_clips split points
    splits = splits[:num_clips]

    # Build mapping
    mapping = []
    start_idx = 0
    for idx, sp in enumerate(splits):
        mapping.append({
            "clip_index": idx,
            "image": images[idx] if idx < len(images) else images[-1],
            "word_start_index": start_idx,
            "word_end_index": sp,
            "transition": "crossfade"
        })
        start_idx = sp + 1

    # Handle leftover words
    if start_idx < total_words and mapping:
        mapping[-1]['word_end_index'] = total_words - 1

    return generate_config_from_mapping(words, mapping, transition_duration,
                                         voiceover_file, bg_music_file, font_file)


def verify_output(config: dict, total_words_expected: int):
    """Verify that no words were lost in the generation process."""
    total_words_in_config = 0
    for clip in config.get('clips', []):
        for chunk in clip.get('text_chunks', []):
            total_words_in_config += len(chunk.get('words', []))

    print(f"  ✅ Words in voice_details.json: {total_words_expected}")
    print(f"  ✅ Words in video_config.json:  {total_words_in_config}")

    if total_words_in_config == total_words_expected:
        print(f"  ✅ ZERO DATA LOSS — All {total_words_expected} words accounted for!")
    else:
        diff = total_words_expected - total_words_in_config
        print(f"  ⚠️  WARNING: {abs(diff)} word(s) {'missing' if diff > 0 else 'extra'}!")

    # Check for negative timings
    negative_timings = 0
    for clip in config.get('clips', []):
        for chunk in clip.get('text_chunks', []):
            for w in chunk.get('words', []):
                if w['start'] < -0.001 or w['end'] < -0.001:
                    negative_timings += 1

    if negative_timings == 0:
        print(f"  ✅ No negative timings detected.")
    else:
        print(f"  ⚠️  WARNING: {negative_timings} negative timing(s) found!")

    print(f"  ✅ Total clips: {len(config.get('clips', []))}")


def main():
    print("=" * 60)
    print("  🎬 Professional Video Config Generator")
    print("=" * 60)

    # Determine project root
    project_root = get_project_root()
    print(f"\n📂 Project root: {project_root}")

    # Resolve all paths relative to project root
    voice_path = os.path.join(project_root, 'voice_details.json')
    mapping_path = os.path.join(project_root, 'image_mapping.json')
    output_path = os.path.join(project_root, 'video_config.json')
    images_dir = os.path.join(project_root, 'assets', 'images')
    voiceovers_dir = os.path.join(project_root, 'assets', 'voiceovers')
    music_dir = os.path.join(project_root, 'assets', 'music')
    fonts_dir = os.path.join(project_root, 'assets', 'fonts')

    # Load voice details
    if not os.path.exists(voice_path):
        print(f"❌ ERROR: {voice_path} not found!")
        sys.exit(1)

    words = load_voice_details(voice_path)
    print(f"\n📝 Loaded {len(words)} words from voice_details.json")
    print(f"   Audio duration: {words[-1]['end']:.2f}s")

    # Discover assets dynamically
    voiceover_file = discover_voiceover(voiceovers_dir)
    bg_music_file = discover_bg_music(music_dir)
    font_file = discover_font(fonts_dir)

    print(f"   Voiceover: {voiceover_file or '(none found)'}")
    print(f"   BG Music:  {bg_music_file or '(none found)'}")
    print(f"   Font:      {font_file}")

    # Check for AI-generated mapping
    if os.path.exists(mapping_path):
        print(f"\n🎯 Found AI-generated image mapping: image_mapping.json")
        mapping = load_image_mapping(mapping_path)
        print(f"   Clips in mapping: {len(mapping)}")
        config = generate_config_from_mapping(words, mapping, voiceover_file=voiceover_file,
                                              bg_music_file=bg_music_file, font_file=font_file)
    else:
        print(f"\n⚠️  No image_mapping.json found. Using auto-distribution fallback.")
        images = discover_images(images_dir)
        print(f"   Found {len(images)} images in assets/images/")
        if not images:
            print("❌ ERROR: No images found in assets/images/!")
            sys.exit(1)
        config = generate_config_auto(words, images, voiceover_file=voiceover_file,
                                      bg_music_file=bg_music_file, font_file=font_file)

    # Write output
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print(f"\n📄 Generated: video_config.json")

    # Verification
    print(f"\n{'=' * 60}")
    print(f"  🔍 Verification Report")
    print(f"{'=' * 60}")
    verify_output(config, len(words))

    print(f"\n{'=' * 60}")
    print(f"  ✅ Done! Run 'make run' to render the video.")
    print(f"{'=' * 60}")


if __name__ == '__main__':
    main()
