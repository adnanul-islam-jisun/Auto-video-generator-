import json

with open('voice_details.json', 'r') as f:
    data = json.load(f)

words = data['results'][0]['alternatives'][0]['words']

sentences = []
current_sentence = []
start_idx = 0

for i, w in enumerate(words):
    current_sentence.append(w['word'])
    if w['word'][-1] in ('।', '?', '.', '!'):
        print(f"[{start_idx} - {i}] {' '.join(current_sentence)}")
        current_sentence = []
        start_idx = i + 1

if current_sentence:
    print(f"[{start_idx} - {len(words)-1}] {' '.join(current_sentence)}")
