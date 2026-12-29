"""python3 -m pytest tests/test_hoa_tiet.py"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
import dan_trang as dt
import hoa
import viec


def nen(ma, i=0):
    return " ".join([ma, *hoa.DS[ma]["bo"][i]])


@pytest.mark.parametrize("ma", hoa.DS)
def test_moi_hoa_tiet_co_bo_mau_dung_va_ve_duoc(ma):
    d = hoa.DS[ma]
    assert 3 <= len(d["bo"]) <= 5 and all(hoa.hop_le(nen(ma, i)) for i in range(len(d["bo"])))
    assert len(d["goc"]) == len(d["bo"][0]) and d["goc"][d["chinh"]] is not None
    a, b = (np.asarray(hoa.nen_trang(nen(ma, i), 540, 675)).astype(int) for i in (0, 1))
    assert a.shape == (675, 540, 3) and a.std((0, 1)).max() > .5  # co hoa tiet, khong phai mau tron
    assert abs(a - b).mean() > 2  # doi bo mau thi hinh doi theo


@pytest.mark.parametrize("ma", [m for m, d in hoa.DS.items() if not d["vai"] and d["o"][0]])
def test_o_lap_lai_lien_mach(ma):
    w, h = hoa.DS[ma]["o"]
    a = np.asarray(hoa.nen_trang(nen(ma), 1080, 1350))
    if w * 2 <= 1080:
        assert np.array_equal(a[:, :w], a[:, w:w * 2])
    if h * 2 <= 1350:
        assert np.array_equal(a[:h], a[h:h * 2])


def test_co_hoa_van_theo_trang_khong_theo_do_phan_giai():
    """Ban xem truoc nho va file xuat lon phai cung mot hinh."""
    lon = hoa.nen_trang(nen("g1"), 2160, 2700).resize((540, 675))
    assert abs(np.asarray(lon).astype(int) - np.asarray(hoa.nen_trang(nen("g1"), 540, 675))).mean() < 6
    doi = hoa.nen_trang(nen("g1"), 2160, 1350, 2)  # hai trang canh nhau: hoa van to bang mot trang
    assert np.array_equal(np.asarray(doi)[:, :1080], np.asarray(hoa.nen_trang(nen("g1"), 1080, 1350)))


def test_cai_dat_nen():
    cd = dict(viec.MAC_DINH)
    for v in ("#FAF7F2", nen("sen")):
        viec.sua_cd(cd, "nen", v)
        assert cd["nen"] == v
    for v in ("red", "#fff", "sen", "sen #ffffff", "la #ffffff", nen("g1") + " #000000", "../ds #ffffff", ""):
        with pytest.raises(viec.Loi):
            viec.sua_cd(cd, "nen", v)


def test_trang_co_hoa_tiet_nam_duoi_anh():
    k = dt.khung_rieng({"trang": 1, "W": 1080, "H": 1350, "mep": [], "khe": 10, "vung": (0, 0, 0, False)}, [{"h": [.1, .1, .9, .5], "v": [0] * 4, "x": 0, "b": 0}])
    assert np.array_equal(np.asarray(dt.ve(k, [], nen("hong"))), np.asarray(hoa.nen_trang(nen("hong"), 1080, 1350)))
    assert set(dt.ve(k, [], "#123456").getdata()) == {(0x12, 0x34, 0x56)}


def test_mau_goi_y_la_ma_mau():
    assert all(re.fullmatch("#[0-9a-f]{6}", m) for d in hoa.DS.values() for b in d["bo"] for m in b)
