"""
Image Processor Module
Handles loading images, smart resizing, duration assignment, and Ken Burns effect.
"""

import numpy as np
from PIL import Image, ImageFilter
from moviepy import (
    ImageClip,
    VideoClip,
)


def load_and_resize(image_path, resolution):
    """
    Load an image and intelligently resize it to match the target resolution.

    Uses 'fit with blur background' strategy:
    - The image is scaled to fit within the resolution while maintaining aspect ratio.
    - If the image doesn't fill the entire frame, a blurred version of the
      image is used as the background to fill the remaining space.

    Args:
        image_path: Path to the image file.
        resolution: Target resolution as [width, height].

    Returns:
        numpy.ndarray: Processed image as a numpy array (RGB).
    """
    target_w, target_h = resolution
    img = Image.open(image_path).convert("RGB")
    orig_w, orig_h = img.size

    # Calculate aspect ratios
    target_ratio = target_w / target_h
    img_ratio = orig_w / orig_h

    # Check if image already matches target aspect ratio (within tolerance)
    if abs(img_ratio - target_ratio) < 0.01:
        # Simple resize
        result = img.resize((target_w, target_h), Image.LANCZOS)
        return np.array(result)

    # Strategy: Fit with Blur Background
    # Step 1: Create blurred background by stretching and blurring
    bg = img.resize((target_w, target_h), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=30))

    # Step 2: Scale the image to fit within the target resolution
    if img_ratio > target_ratio:
        # Image is wider — fit by width
        new_w = target_w
        new_h = int(target_w / img_ratio)
    else:
        # Image is taller — fit by height
        new_h = target_h
        new_w = int(target_h * img_ratio)

    fitted = img.resize((new_w, new_h), Image.LANCZOS)

    # Step 3: Center the fitted image on the blurred background
    offset_x = (target_w - new_w) // 2
    offset_y = (target_h - new_h) // 2
    bg.paste(fitted, (offset_x, offset_y))

    return np.array(bg)


def apply_ken_burns(clip, zoom_ratio=0.04):
    """
    Apply a subtle Ken Burns (zoom/pan) effect to a clip.

    Creates a slow zoom-in effect that makes static images feel more dynamic.

    Args:
        clip: A MoviePy ImageClip or VideoClip.
        zoom_ratio: Maximum zoom amount (0.04 = 4% zoom over the duration).

    Returns:
        VideoClip: Clip with Ken Burns effect applied.
    """
    w, h = clip.size
    duration = clip.duration

    def make_frame(t):
        # Calculate zoom factor: starts at 1.0, ends at 1.0 + zoom_ratio
        progress = t / duration if duration > 0 else 0
        zoom = 1.0 + (zoom_ratio * progress)

        # Calculate the crop region (zoom from center)
        new_w = int(w / zoom)
        new_h = int(h / zoom)
        x_offset = (w - new_w) // 2
        y_offset = (h - new_h) // 2

        # Get the frame and crop/resize
        frame = clip.get_frame(t)

        # Crop the center region
        cropped = frame[y_offset : y_offset + new_h, x_offset : x_offset + new_w]

        # Resize back to original dimensions
        from PIL import Image as PILImage

        pil_img = PILImage.fromarray(cropped)
        pil_img = pil_img.resize((w, h), PILImage.LANCZOS)

        return np.array(pil_img)

    return VideoClip(make_frame, duration=duration).with_fps(clip.fps or 24)


def create_image_clips(config, apply_kb=True):
    """
    Create a list of video clips from images defined in the configuration.

    Args:
        config: Validated configuration dictionary.
        apply_kb: Whether to apply Ken Burns effect.

    Returns:
        list: List of MoviePy VideoClip/ImageClip objects.
    """
    resolution = config["output"]["resolution"]
    fps = config["output"]["fps"]
    clips = []

    for i, clip_config in enumerate(config.get("clips", [])):
        image_path = clip_config["image"]
        duration = clip_config.get("duration", 5.0)

        print(f"  [Image {i + 1}/{len(config['clips'])}] Loading: {image_path}")

        # Load and resize image
        img_array = load_and_resize(image_path, resolution)

        # Create ImageClip with specified duration
        clip = ImageClip(img_array, duration=duration).with_fps(fps)

        # Apply Ken Burns effect for a more dynamic feel
        if apply_kb:
            clip = apply_ken_burns(clip, zoom_ratio=0.04)

        clips.append(clip)

    return clips
