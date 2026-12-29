"""Apple Vision tren macOS that: phai cham duoc diem va tim duoc vung gay chu y. May khac macOS thi bo qua.   python3 -m pytest tests"""
import subprocess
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


@pytest.mark.skipif(pt.Vision is None, reason="can macOS")
def test_nhieu_luong_goi_apple_vision_lan_dau():
    """PyObjC tim ham lan dau ma nhieu luong cung goi thi loi, anh do mat diem. Phai thu trong tien trinh moi."""
    ma = """
import sys, threading
sys.setswitchinterval(1e-6)
import phan_tich as pt
ten = [(pt.Quartz, "CVPixelBuffer" + t) for t in ("LockBaseAddress", "GetWidth", "GetHeight", "GetBytesPerRow", "GetBaseAddress", "UnlockBaseAddress")]
cho, loi = threading.Barrier(8), []
def thu():
    for m, t in ten:
        cho.wait()
        try:
            getattr(m, t)
        except Exception as e:
            loi.append(repr(e))
ds = [threading.Thread(target=thu) for _ in range(8)]
[d.start() for d in ds]
[d.join() for d in ds]
sys.exit(str(loi) if loi else 0)
"""
    for _ in range(3):
        kq = subprocess.run([sys.executable, "-c", ma], cwd=Path(pt.__file__).parent, capture_output=True, text=True, timeout=60)
        assert kq.returncode == 0, kq.stderr
