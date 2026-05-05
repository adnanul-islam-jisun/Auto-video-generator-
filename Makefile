# Auto Video Create - Makefile

# Variables
PYTHON = python3
PIP = pip3
CONFIG = video_config.json
SRC_DIR = src
OUTPUT_DIR = output

.PHONY: help setup run preview dry-run test voice_details clean

# Default target
help:
	@echo "=================================================="
	@echo "       AUTO VIDEO CREATE - CONTROL PANEL"
	@echo "=================================================="
	@echo "Usage:"
	@echo "  make setup     - Install dependencies (FFmpeg + Python libs)"
	@echo "  make run       - Generate video using video_config.json"
	@echo "  make preview   - Fast low-res 15-second render for quick checking"
	@echo "  make dry-run   - Validate configuration without rendering"
	@echo "  make test      - Create sample assets and run a test render"
	@echo "  make voice_details - Auto-generate voice_details.json using Google Cloud Speech-to-Text"
	@echo "  make clean     - Remove output videos and Python cache"
	@echo "=================================================="

# Install system and python dependencies
setup:
	@echo "[Setup] Installing system dependencies via Homebrew..."
	brew install ffmpeg libraqm freetype harfbuzz fribidi || echo "Some dependencies might already be installed."
	@echo "[Setup] Installing Python dependencies from requirements.txt..."
	$(PYTHON) -m pip install -r requirements.txt
	@echo "[Setup] Enforcing Bengali support (reinstalling Pillow with RAQM)..."
	$(PYTHON) -m pip install --upgrade --force-reinstall --no-binary Pillow Pillow
	@echo "[Setup] Verifying Bengali RAQM support..."
	@$(PYTHON) -c "from PIL import features; print('  >> RAQM support:', features.check('raqm'))"
	@echo "[Setup] Done. All dependencies installed."

# Generate final video
run:
	@echo "[Run] Generating video..."
	$(PYTHON) -m src.main --config $(CONFIG)

# Generate fast preview
preview:
	@echo "[Preview] Generating 15s low-res preview video..."
	$(PYTHON) -m src.main --config $(CONFIG) --preview

# Validate config only
dry-run:
	@echo "[Dry Run] Validating configuration..."
	$(PYTHON) -m src.main --config $(CONFIG) --dry-run

# Run a full test with auto-generated sample assets
test:
	@echo "[Test] Creating sample assets..."
	@mkdir -p assets/images assets/watermark assets/voiceovers assets/music
	@$(PYTHON) -c "from PIL import Image; import os; \
	colors = [(52, 152, 219), (46, 204, 113), (231, 76, 60)]; \
	[Image.new('RGB', (800, 600), c).save(f'assets/images/image{i+1}.jpg') for i, c in enumerate(colors)]; \
	wm = Image.new('RGBA', (200, 60), (255, 255, 255, 180)); \
	wm.save('assets/watermark/logo.png')"
	@echo "[Test] Assets created. Starting render..."
	$(PYTHON) -m src.main --config $(CONFIG)

# Generate voice details using Google Cloud Speech-to-Text
voice_details:
	@echo "[Transcribe] Generating voice details from audio in assets/voiceovers/..."
	@export GOOGLE_APPLICATION_CREDENTIALS=".credentials/gcp-key.json" && $(PYTHON) -m src.generate_voice_details


# Cleanup
clean:
	@echo "[Clean] Removing output videos..."
	rm -rf $(OUTPUT_DIR)/*.mp4
	@echo "[Clean] Removing Python cache files..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "[Clean] Done."
