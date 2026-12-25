"""Apple Vision tren macOS that: phai cham duoc diem va tim duoc vung gay chu y. May khac macOS thi bo qua.   python3 -m pytest tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import pytest
from PIL import Image, ImageDraw

import phan_tich as pt


@pytest.mark.skipif(pt.Vision is None, reason="can macOS")
def test_apple_vision_tim_vung_gay_chu_y():
    im = Image.new("RGB", (1200, 800), (225, 225, 225))
    ImageDraw.Draw(im).ellipse((820, 260, 1060, 500), fill=(210, 30, 30))
    _, _, tam, than = pt.apple_vision(im)
    assert tam and tam[0] > .55 and .25 < tam[1] < .75
    assert than == []
