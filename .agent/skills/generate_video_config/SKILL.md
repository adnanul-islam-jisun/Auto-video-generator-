# Antigravity Skill: Video Configuration Generator

## 🎯 Objective
Enable the Antigravity AI agent to autonomously analyze a voiceover transcript and a repository of image assets, intelligently synchronize them, and generate a perfectly formatted `video_config.json` file for the automated video editing pipeline.

## ⚙️ Trigger Condition
Execute this skill automatically whenever the user asks to "write a video script", "create a video", or "generate video config". 
*Crucial Note:* The user will NOT provide images, voiceovers, or transcripts in the chat. You must discover them autonomously.

---

## 🤖 Execution Steps for Antigravity

### 1. Autonomous Asset Discovery & Context Gathering
- **Action:** Use directory listing tools to scan the `assets/images/` directory and identify all available image assets.
- **Action:** Scan the `assets/voiceovers/` directory to identify the target voiceover file or transcript file.
- **Action:** Scan the `assets/music/` and `assets/watermark/` directories for supplementary assets.
- *Constraint:* Do NOT ask the user to provide images or audio in the chat. If the `assets/` directories are empty, instruct the user to place their files in the respective folders first.

### 2. Semantic Analysis & Segmentation
- **Action:** Analyze the provided voiceover transcript.
- **Action:** Break the text down into logical "scenes" or "segments" based on natural pauses, sentence boundaries, or shifts in topic. 
- **Action:** Estimate the duration of each segment. (Rule of thumb: Average speaking rate is ~130 words per minute, or ~2.5 words per second).

### 3. Intelligent Synchronization (Image Mapping)
- **Action:** Analyze the semantic meaning of each available image (based on filename or user description).
- **Action:** Map the most contextually relevant image to each voiceover segment.
- *Constraint:* You MUST utilize ALL images provided by the user at least once. If there are more segments than images, logically reuse images (e.g., return to a title or general image for concluding segments).

### 4. Subtitle Generation
- **Action:** Extract the exact spoken text corresponding to each segment.
- **Action:** Assign this text to the `subtitle.text` property for that specific clip.
- *Constraint:* Keep subtitles concise. If a segment's text is too long for the screen, split the segment into two consecutive clips using the same image.

### 5. Cinematic Configuration
- **Action:** Assign logical transitions. (e.g., `fade_black` for major topic changes, `crossfade` for smooth continuation, `slide_left` for dynamic flow).
- **Action:** Configure the global watermark to use `logo.png` from `assets/watermark/` with appropriate opacity and position.
- **Action:** Set background music volume and ducking settings ensuring the voiceover remains clear.

### 6. JSON Generation & Output
- **Action:** Generate the final JSON configuration.
- **Action:** Use the `write_to_file` or `replace_file_content` tool to write the output directly to `video_config.json`. Do NOT just print it in the chat; modify the file directly.

---

## 📄 Strict Output Schema Reference

The generated `video_config.json` MUST strictly adhere to this structure:

```json
{
  "output": {
    "resolution": [1920, 1080],
    "fps": 24,
    "filename": "final_video.mp4"
  },
  "clips": [
    {
      "image": "image1.jpg",
      "voiceover": "voice1.mp3",
      "duration": 5.5,
      "transition": "crossfade",
      "subtitle": {
        "text": "Exact spoken words for this specific segment.",
        "position": "bottom"
      }
    }
  ],
  "background_music": {
    "file": "bg_music.mp3",
    "volume": 0.2,
    "duck_volume": 0.05
  },
  "watermark": {
    "enabled": true,
    "file": "logo.png",
    "position": "top_right",
    "opacity": 0.8,
    "size": 150,
    "margin": 20
  },
  "subtitles": {
    "enabled": true,
    "default_font": "Arial",
    "default_font_size": 40,
    "default_color": "white",
    "default_bg_color": "rgba(0,0,0,0.6)",
    "default_position": "bottom"
  }
}
```

*Note to Antigravity: Ensure all relative file paths in the JSON match the actual filenames present in the `assets/` subdirectories.*
