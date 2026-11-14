"""Unit test for inspect-image script."""
import pytest
from pathlib import Path
import subprocess
import sys
from PIL import Image

def test_inspect_image_cli(tmp_path):
    # Create a synthetic 512x512 test image with distinct light and dark regions
    img = Image.new("RGB", (512, 512), color=(50, 50, 50))
    # Draw a bright center rectangle
    for y in range(150, 362):
        for x in range(150, 362):
            img.putpixel((x, y), (220, 200, 180))

    img_path = tmp_path / "test_artwork.png"
    img.save(img_path)

    out_dir = tmp_path / "review_output"
    script = Path(__file__).resolve().parents[1] / "scripts" / "inspect-image"

    res = subprocess.run(
        [sys.executable, str(script), str(img_path), "--output-dir", str(out_dir)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert "Dual-Scale Art Director Inspection Generated" in res.stdout

    assert (out_dir / "thumbnail_256.png").is_file()
    assert (out_dir / "luminance_mask.png").is_file()
    assert (out_dir / "crop_center.png").is_file()
    assert (out_dir / "crop_edge.png").is_file()
    assert (out_dir / "crop_dark.png").is_file()
    assert (out_dir / "crop_bright.png").is_file()
    assert (out_dir / "review.html").is_file()
