"""
Auto Video Create - CLI Entry Point
Automated video editing tool using MoviePy and FFmpeg.
"""

import argparse
import os
import sys
import time

# Add parent directory to path for module imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config_loader import load_config, print_config_summary
from src.composer import compose_video
from src.renderer import render_video


def main():
    parser = argparse.ArgumentParser(
        description="Auto Video Create - Automated Video Editing Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main --config video_config.json
  python -m src.main --config video_config.json --output ./my_videos/
  python -m src.main --config video_config.json --dry-run
        """,
    )

    parser.add_argument(
        "--config", "-c",
        required=True,
        help="Path to the video configuration JSON file.",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Override output directory (default: ./output/).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate config and show summary without rendering.",
    )
    parser.add_argument(
        "--no-ken-burns",
        action="store_true",
        help="Disable Ken Burns (zoom/pan) effect on images.",
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Generate a fast, low-resolution 15-second preview of the video.",
    )

    args = parser.parse_args()

    # Banner
    print()
    print("╔═══════════════════════════════════════════════╗")
    print("║       AUTO VIDEO CREATE                      ║")
    print("║       Automated Video Editing Tool            ║")
    print("╚═══════════════════════════════════════════════╝")
    print()

    # Load and validate config
    try:
        print("[Config] Loading configuration...")
        config = load_config(args.config)

        # Override output path if specified
        if args.output:
            output_dir = args.output
            os.makedirs(output_dir, exist_ok=True)
            filename = os.path.basename(config["output"]["filename"])
            config["output"]["filename"] = os.path.join(output_dir, filename)

        print_config_summary(config)

    except (FileNotFoundError, ValueError) as e:
        print(f"\n[ERROR] {e}")
        sys.exit(1)

    # Dry run mode
    if args.dry_run:
        print("\n[Dry Run] Configuration is valid. No video will be rendered.")
        print("[Dry Run] Remove --dry-run flag to generate the video.")
        sys.exit(0)

    # Preview mode adjustments
    if args.preview:
        print("\n[Preview Mode] Active. Lowering resolution, FPS, and duration...")
        orig_res = config["output"]["resolution"]
        config["output"]["resolution"] = [int(orig_res[0] / 3), int(orig_res[1] / 3)]
        config["output"]["fps"] = 15
        out_dir = os.path.dirname(config["output"]["filename"])
        config["output"]["filename"] = os.path.join(out_dir, "preview_video.mp4")

    # Full pipeline
    total_start = time.time()

    try:
        # Compose
        print("\n[Pipeline] Starting video composition...")
        composed = compose_video(config)

        if args.preview:
            preview_dur = min(15.0, composed.duration)
            print(f"  [Preview Mode] Trimming video to {preview_dur} seconds...")
            composed = composed.subclipped(0, preview_dur)

        # Render
        print("\n[Pipeline] Starting render...")
        output_path = render_video(composed, config)

        total_elapsed = time.time() - total_start

        print(f"\n{'=' * 50}")
        print(f"  ALL DONE!")
        print(f"  Total time: {total_elapsed:.1f}s")
        print(f"  Video saved to: {output_path}")
        print(f"{'=' * 50}")

    except Exception as e:
        print(f"\n[ERROR] Video creation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
