"""Tam vung gay chu y. Chay duoc ca khi khong co Vision, vi loi o day bi apple_vision nuot mat.   python3 -m pytest tests"""
import sys
from pathlib import Path

import numpy as np
import pytest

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
