# Auto Video Create 🎬

Python ভিত্তিক স্বয়ংক্রিয় ভিডিও এডিটিং টুল। ছবি, ভয়েসওভার, এবং ব্যাকগ্রাউন্ড মিউজিক থেকে প্রফেশনাল ভিডিও তৈরি করুন — কোনো ম্যানুয়াল এডিটিং ছাড়াই।

## Features

- **Image-to-Video**: ছবি থেকে স্বয়ংক্রিয়ভাবে ভিডিও ক্লিপ তৈরি
- **Smart Resize**: যেকোনো সাইজের ছবি স্বয়ংক্রিয়ভাবে 1920x1080 এ রিসাইজ (blur background সহ)
- **Ken Burns Effect**: ছবিতে সূক্ষ্ম zoom/pan ইফেক্ট
- **5 ধরনের Transitions**: Crossfade, Slide Left/Right, Fade Black/White + Random মোড
- **Audio Ducking**: ভয়েসওভারের সময় মিউজিক ভলিউম স্বয়ংক্রিয়ভাবে কমে যায়
- **Subtitles**: কনফিগ-ড্রিভেন সাবটাইটেল ওভারলে
- **Watermark/Logo**: কাস্টম পজিশন ও অপাসিটি সহ লোগো ওভারলে
- **JSON Config**: সবকিছু একটি JSON ফাইল থেকে কন্ট্রোল করুন

## Installation

### Prerequisites
- Python 3.9+
- FFmpeg

```bash
# Install FFmpeg (macOS)
brew install ffmpeg

# Install Python dependencies
pip install -r requirements.txt
```

## Usage

### Quick Start

1. `assets/images/` ফোল্ডারে ছবি রাখুন
2. `assets/voiceovers/` ফোল্ডারে ভয়েসওভার রাখুন (optional)
3. `assets/music/` ফোল্ডারে ব্যাকগ্রাউন্ড মিউজিক রাখুন (optional)
4. `assets/watermark/` ফোল্ডারে লোগো রাখুন (optional)
5. `video_config.json` ফাইল এডিট করুন
6. কমান্ড রান করুন:

```bash
# ভিডিও তৈরি
python -m src.main --config video_config.json

# শুধু কনফিগ চেক (ভিডিও তৈরি হবে না)
python -m src.main --config video_config.json --dry-run

# কাস্টম আউটপুট ফোল্ডার
python -m src.main --config video_config.json --output ./my_videos/
```

## Configuration

`video_config.json` ফাইলে সব সেটিংস কন্ট্রোল করুন:

```json
{
  "output": { "resolution": [1920, 1080], "fps": 24, "filename": "final_video.mp4" },
  "clips": [
    {
      "image": "image1.jpg",
      "voiceover": "voice1.mp3",
      "duration": 5.0,
      "transition": "random",
      "subtitle": { "text": "Your subtitle text", "position": "bottom" }
    }
  ],
  "background_music": { "file": "bg_music.mp3", "volume": 0.3, "duck_volume": 0.08 },
  "watermark": { "enabled": true, "file": "logo.png", "position": "top_right", "opacity": 0.7 }
}
```

## Project Structure

```
├── assets/
│   ├── images/        # Input images
│   ├── voiceovers/    # Voice recordings
│   ├── music/         # Background music
│   ├── fonts/         # Custom fonts
│   └── watermark/     # Logo/watermark
├── output/            # Generated videos
├── src/
│   ├── main.py            # CLI entry point
│   ├── config_loader.py   # Config validation
│   ├── image_processor.py # Image processing
│   ├── transitions.py     # Transition effects
│   ├── subtitle_engine.py # Text overlays
│   ├── audio_processor.py # Audio handling
│   ├── composer.py        # Final composition
│   └── renderer.py        # FFmpeg export
└── video_config.json      # Configuration file
```
