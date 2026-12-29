"""Khung rat lon danh cho anh co nguoi va thay boi canh; anh decor nam o khung nho hon hoac lam nen.   python3 -m pytest tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import numpy as np

import dan_trang as dt
import viec


def anh(ten, tl=1.5, mat=.12, diem=.5):
    """mat: chieu cao mat so voi anh, 0 la khong co nguoi."""
    v = np.zeros(4, np.float32)
    v[0] = 1
    return {"ten": ten, "tl": tl, "diem": diem, "tam": None, "w": 6000, "mat": [{"hop": [.45, .3, .45 + mat / tl, .3 + mat], "huong": 0}] if mat else [],
            "v": v, "gio": 0, "tab": "lam-le", "den_trang": False, "sang": 50, "am": 0, "doan": 0}


def khung(*hops):
    """Trang doi 2000 x 1250."""
    cac_o = [{"hop": h, "anh": h, "tl": (h[2] - h[0]) / (h[3] - h[1]), "dt": (h[2] - h[0]) * (h[3] - h[1])} for h in map(list, hops)]
    dt._tranh(cac_o, [], 2000, 1000 * 1250)
    return {"o": cac_o}


RUOI = khung((0, 0, 1500, 1250), (1540, 40, 1960, 320), (1540, 360, 1960, 640))  # mot anh tran mot trang ruoi, hai anh nho


def test_khung_rat_lon_lay_anh_nguoi_co_boi_canh():
    cho = dt.dat([anh("can_mat", mat=.5, diem=.9), anh("hoa", mat=0, diem=.9), anh("canh_rong", diem=.1)], RUOI)
    assert cho[0]["ten"] == "canh_rong"


def test_decor_nhuong_khung_lon():
    k = khung((0, 0, 1000, 700), (1100, 0, 1600, 350))
    assert dt.dat([anh("hoa", mat=0, diem=1), anh("doi", diem=.1)], k)[0]["ten"] == "doi"


def test_khong_ep_anh_doc_vao_khung_ngang():
    k = khung((0, 0, 2000, 800), (0, 850, 250, 1250))
    assert dt.dat([anh("can_mat", 2.2, mat=.5), anh("doc_rong", .6)], k)[0]["ten"] == "can_mat"


def test_decor_lam_nen_khong_bi_doi():
    nen = khung((0, 0, 2000, 1250), (100, 100, 700, 500))
    assert dt.dat([anh("hoa", mat=0), anh("doi")], nen)[0]["ten"] == "hoa"


def test_decor_hiem_khi_vao_khung_lon():
    ds = dt.nap_khung("album", viec.tim_kho("album", "", "25x35"), dict(viec.MAC_DINH, sat_mep=False))
    lon = lambda ds_anh: sum(o["co"] >= dt.LON for k, nhom in dt.xep(ds_anh, ds, "album") for a, o in zip(nhom, k["o"]) if not a["mat"])
    assert lon([anh(f"d{i}", 1.5 if i % 3 else .67, mat=0) for i in range(12)]) <= 1  # truoc khi co quy tac nay la 4
