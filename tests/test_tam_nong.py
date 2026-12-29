"""Tam vung gay chu y. Chay duoc ca khi khong co Vision, vi loi o day bi apple_vision nuot mat.   python3 -m pytest tests"""
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import phan_tich as pt


def test_tam_vung_nong_nhat(monkeypatch):
    m = np.full((40, 80), .1, np.float32)
    m[4:12, 56:72] = 1  # tam o x = 64/80, y = 8/40
    monkeypatch.setattr(pt, "doc_pb", lambda pb, kieu: m)
    assert pt.tam_nong(None) == pytest.approx([.8, .2])


def test_ban_do_trong(monkeypatch):
    monkeypatch.setattr(pt, "doc_pb", lambda pb, kieu: np.zeros((4, 4), np.float32))
    assert pt.tam_nong(None) is None


def test_vision_loi_thi_lan_sau_cham_lai(monkeypatch, tmp_path):
    (tmp_path / "anh").mkdir()
    Image.effect_noise((600, 400), 60).convert("RGB").save(tmp_path / "anh" / "a.jpg")
    lan = []

    def vision(im):
        lan.append(1)
        return (None, None, None, None) if len(lan) == 1 else (.7, None, [.5, .5], [])
    monkeypatch.setattr(pt, "apple_vision", vision)
    chay = lambda: pt.phan_tich(tmp_path / "anh", tmp_path / "cache.json")[0][0]
    assert chay()["dep"] is None  # anh van dung duoc bang cac diem khac
    assert chay()["dep"] == .7
    assert chay()["dep"] == .7 and len(lan) == 2  # lan ba lay tu cache
