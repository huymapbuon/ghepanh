"""Bo khung mau: so lieu dung va khung nhieu anh xep, ve duoc.   python3 -m pytest tests"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("GHEPANH_HOME", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import numpy as np
import pytest
from PIL import Image

import dan_trang as dt

KHUNG = json.loads(dt.F_KHUNG.read_text(encoding="utf-8"))["khung"]
CD = {"bleed_mm": 3, "le_mm": 10, "khe_mm": 3, "gay_mm": 8, "sat_mep": False, "tung_trang": False}


def test_so_lieu():
    assert len({k["id"] for k in KHUNG}) == len({k["ten"] for k in KHUNG}) == len(KHUNG)
    for k in KHUNG:
        assert k["so_anh"] == len(k["o"]) == int(k["id"][2:4]), k["id"]
        for o in k["o"]:
            x, y, w, h = o["o"]
            assert w > 0 and h > 0 and min(x, y) > -.001 and x + w < k["trang"] + .001 and y + h < 1.001, k["id"]


@pytest.mark.parametrize("n", [8, 9, 10, 11, 12, 14, 20, 21])
def test_album_nhieu_anh(n, tmp_path):
    Image.new("RGB", (600, 400), "#888").save(tmp_path / "a.jpg")
    nhom = [{"ten": str(i), "path": tmp_path / "a.jpg", "w": 600, "h": 400, "tl": 1.5, "mat": [], "tam": None, "diem": .5, "den_trang": False} for i in range(n)]
    ds = [k for k in dt.nap_khung("album", {"w": 25, "h": 35}, CD) if k["n"] == n]
    assert ds
    for k in ds:
        nho = dt.thu_nho(k, 400)
        assert dt.ve(nho, dt.dat(nhom, nho), "#ffffff", nhap=True).size == (nho["W"], nho["H"])


def test_tu_xep_khong_dung_khung_qua_nhieu_anh():
    """Khung hon TU_XEP anh chi danh cho nguoi dung tu chon."""
    anh = [{"ten": str(i), "w": 6000, "h": 4000, "tl": 1.5, "mat": [], "tam": None, "diem": .5, "doan": 0, "gio": 0, "tab": 0, "v": np.ones(4) / 2, "sang": .5, "am": 0, "den_trang": False} for i in range(60)]
    ds = dt.nap_khung("album", {"w": 25, "h": 35}, CD)
    assert max(k["n"] for k in ds) > dt.TU_XEP >= max(k["n"] for k, _ in dt.xep(anh, ds, "album"))
