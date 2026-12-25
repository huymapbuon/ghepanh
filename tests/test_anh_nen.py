"""Anh nam duoi anh khac nen la anh khong co mat nguoi.   python3 -m pytest tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import dan_trang as dt


def anh(ten, tl, mat=True, diem=.5):
    return {"ten": ten, "tl": tl, "diem": diem, "tam": None, "w": 4000, "mat": [{"hop": [.4, .2, .6, .4], "huong": 0}] if mat else []}


def khung(*hops):
    cac_o = [{"hop": h, "anh": h, "tl": (h[2] - h[0]) / (h[3] - h[1]), "dt": (h[2] - h[0]) * (h[3] - h[1])} for h in map(list, hops)]
    dt._tranh(cac_o, [], 1000)
    return {"o": cac_o}


NEN = khung((0, 0, 1000, 1250), (100, 850, 400, 1200), (600, 850, 900, 1200))


def test_anh_khong_mat_lam_nen():
    cho = dt.dat([anh("doi", .8, diem=.9), anh("hoa", .8, mat=False, diem=.1), anh("co_dau", .8)], NEN)
    assert cho[0]["ten"] == "hoa" and {a["ten"] for a in cho[1:]} == {"doi", "co_dau"}


def test_chon_anh_decor_hop_dang_nhat():
    cho = dt.dat([anh("doi", 1.5), anh("hoa", .8, mat=False), anh("ban_tiec", .5, mat=False)], NEN)
    assert cho[0]["ten"] == "hoa"


def test_khong_co_decor_thi_giu_cach_cu():
    cho = dt.dat([anh("a", .8, diem=.9), anh("b", .8), anh("c", .8)], NEN)
    assert cho[0]["ten"] == "a"


def test_anh_canh_nhau_khong_bi_doi():
    k = khung((0, 0, 600, 750), (620, 0, 1000, 475))
    assert dt.dat([anh("doi", .8, diem=.9), anh("hoa", .8, mat=False)], k)[0]["ten"] == "doi"
