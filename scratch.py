import json
import os
import math

# Load voice details
with open('voice_details.json', 'r') as f:
    voice_data = json.load(f)

words = voice_data['results'][0]['alternatives'][0]['words']

# parse timestamps
for w in words:
    start_str = w.get('startOffset', '0s')
    end_str = w.get('endOffset', '0s')
    w['start'] = float(start_str.replace('s', ''))
    w['end'] = float(end_str.replace('s', ''))

# Get images
images_dir = 'assets/images'
images = [img for img in os.listdir(images_dir) if img.lower().endswith(('.png', '.jpg', '.jpeg'))]
images.sort()

# We need len(images) clips
num_clips = len(images)
words_per_clip = len(words) / num_clips

# Group words into clips
clip_word_groups = []
current_group = []
for i, w in enumerate(words):
    current_group.append(w)
    # Target index for splitting
    target_split = (len(clip_word_groups) + 1) * words_per_clip
    if i + 1 >= target_split and len(clip_word_groups) < num_clips - 1:
        clip_word_groups.append(current_group)
        current_group = []
clip_word_groups.append(current_group)

# Define transitions
T = 1.0

clips = []
current_global_time = 0.0

for i, group in enumerate(clip_word_groups):
    if i == 0:
        clip_start_global = 0.0
    else:
        # start right when the previous clip starts transitioning out
        clip_start_global = current_global_time

    # Find the natural end of this clip's words
    last_word_end = group[-1]['end']
    
    # If not the last clip, add T for the transition overlap
    if i < num_clips - 1:
        # the next clip will start T seconds before this clip ends
        # Let's define the end of this clip to be slightly after the last word, 
        # or exactly so that the next clip starts at the midpoint of the gap.
        next_group_start = clip_word_groups[i+1][0]['start']
        # mid point between this word end and next word start
        mid_point = (last_word_end + next_group_start) / 2.0
        
        # We need this clip to end at `mid_point + T/2` and next clip to start at `mid_point - T/2`.
        clip_end_global = mid_point + T / 2.0
    else:
        clip_end_global = max(last_word_end + 1.0, 101.45) # pad the end
    
    clip_duration = clip_end_global - clip_start_global
    
    # Sub-chunk words for display (e.g. 4-5 words per chunk)
    chunks = []
    chunk_words = []
    chunk_start = group[0]['start'] - clip_start_global
    for w in group:
        local_start = w['start'] - clip_start_global
        local_end = w['end'] - clip_start_global
        chunk_words.append({
            "word": w['word'],
            "start": local_start,
            "end": local_end
        })
        if len(chunk_words) >= 5 or w['word'][-1] in '?!।':
            chunks.append({
                "start": chunk_words[0]['start'],
                "end": local_end + 0.2, # slight padding
                "words": chunk_words
            })
            chunk_words = []
            
    if chunk_words:
        chunks.append({
            "start": chunk_words[0]['start'],
            "end": chunk_words[-1]['end'] + 0.2,
            "words": chunk_words
        })
        
    clip_config = {
        "image": images[i],
        "duration": round(clip_duration, 2),
        "transition": "crossfade" if i < num_clips - 1 else "none",
        "text_chunks": chunks
    }
    
    # Only put voiceover in the first clip to prevent duplicating audio
    if i == 0:
        clip_config["voiceover"] = "main_voice.m4a"
        
    clips.append(clip_config)
    
    # next clip starts T seconds before this clip ends
    current_global_time = clip_end_global - T

config = {
  "output": {
    "resolution": [1080, 1920], # Vertical video usually
    "fps": 24,
    "filename": "output/final_video.mp4"
  },
  "dynamic_text": {
    "enabled": True,
    "font": "SolaimanLipi.ttf",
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
  "transitions": {
    "duration": T
  },
  "clips": clips
}

with open('video_config.json', 'w', encoding='utf-8') as f:
    json.dump(config, f, indent=2, ensure_ascii=False)

print("Generated video_config.json")
