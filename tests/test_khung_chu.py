"""Trang khung co chu: ve, phong bi, dai photobooth..."""
import pytest
from PIL import Image, ImageChops

from test_mo_lai import ALBUM, BAI, CAROUSEL, anh, dung, luu, mo  # noqa: F401  (nap truoc: dat duong dan toi app)
from test_phong_su import bai, doi  # noqa: F401
import chu
import dan_trang as dt

TEN = {"ten.chinh": "Lan & Huy", "ten.phu": "25.09.2026", "ten.so": "25", "ten.thang": "09", "ten.dau": "L&H"}
SO_O = {"k6": 1, "k8": 1, "k9": 1, "k10": 1, "n21": 2, "n22": 8, "n24": 1}


def ve(p, k=None, nhap=False):
    k = k or p.sp.trang[0][0]
    return dt.ve(k, p.sp.trang[0][1], "#ffffff", nhap=nhap)


@pytest.mark.parametrize("loai", chu.LOAI_KC)
def test_dat_va_doi_nen(bai, loai):
    k, nhom, _ = doi(bai, 0, loai, "khung-chu", **TEN)
    assert k["n"] == len(nhom) == SO_O[loai]
    assert k.get("nen", "") == chu.NEN_KC.get(loai, "")
    co = ve(bai)
    trong = ve(bai, dict(k, chu=dict(k["chu"], d={})))
    assert ImageChops.difference(co, trong).getbbox()  # chu that su duoc ve
    if loai != "k8":  # nen doi duoc nhu nen thuong
        assert ve(bai, dict(k, nen="#12c848")).getpixel((3, 3)) == (0x12, 0xc8, 0x48)


@pytest.mark.parametrize("co", [(1080, 1920), (1080, 1080), (1200, 630)])
@pytest.mark.parametrize("loai", ["k9", "k10", "n21", "n24"])
def test_giu_ti_le_tren_moi_kho(loai, co):
    g = {"trang": 1, "W": co[0], "H": co[1], "mep": [], "khe": 10, "vung": (0, 0, 0, False)}
    tl = lambda k: [(o["hop"][2] - o["hop"][0]) / (o["hop"][3] - o["hop"][1]) for o in k["o"]]
    goc = dt.khung_chu(dict(g, W=1080, H=1350), {"k": "khung-chu", "l": loai, "d": {}})
    assert tl(dt.khung_chu(g, {"k": "khung-chu", "l": loai, "d": {}})) == pytest.approx(tl(goc), rel=.01)


def test_anh_chi_hien_trong_con_so(bai):
    k, _, _ = doi(bai, 0, "k6", "khung-chu", **TEN)
    o = k["o"][0]["hop"]
    im = ve(bai, dict(k, nen="#12c848"))
    assert im.getpixel((o[0] + 2, o[1] + 2)) == (0x12, 0xc8, 0x48)
    con = sum(n for n, c in im.crop(o).getcolors(1 << 24) if c != (0x12, 0xc8, 0x48)) / ((o[2] - o[0]) * (o[3] - o[1]))
    assert .25 < con < .75
    assert ve(bai, dict(k, nen="#12c848", chu=dict(k["chu"], d={}))).getpixel((o[0] + 2, o[1] + 2)) != (0x12, 0xc8, 0x48)  # chua go so thi de nguyen anh


def test_ten_di_theo_khung_duong_ban(bai):
    k, nhom, _ = doi(bai, 0, "n21", "khung-chu", **TEN)
    qs = dt.ta_o(k)
    qs[0]["h"] = [qs[0]["h"][0] + .2, qs[0]["h"][1], qs[0]["h"][2] + .2, qs[0]["h"][3]]
    moi = dt.khung_rieng(k, qs)
    x = lambda q: next(d[2] for d in chu._dong_chu(q, False) if d[0]["o"] == 0)
    assert x(moi) - x(k) == pytest.approx(.2 * k["W"], abs=2)
    mot = dt.khung_rieng(k, qs[:1])  # bo mot anh thi ten tren khung do cung mat
    assert len(chu._dong_chu(mot, False)) == 1 and ve(bai, mot)


def test_phong_bi_khong_che_mat(bai):
    k, _, _ = doi(bai, 0, "k10", "khung-chu")
    o, giay = k["o"][0], chu.vung_giay(k)[0]
    assert giay in o["tranh"] and not o["nen"]


def test_tu_dien_ngay_va_con_dau(bai):
    assert [chu.dau(t) for t in ("Lan & Huy", "Đức và Nguyệt", "an", "")] == ["L&H", "Đ&N", "A", ""]
    bai.so["ngay"] = "2026-09-25"
    k, _, _ = doi(bai, 0, "k6", "khung-chu")
    assert (k["chu"]["d"]["ten.so"], k["chu"]["d"]["ten.thang"]) == ("25", "09")
    doi(bai, 0, "k9", "khung-chu", **{"ten.chinh": "Lan & Huy"})
    k, _, _ = doi(bai, 0, "k10", "khung-chu")
    assert k["chu"]["d"]["ten.dau"] == "L&H"


def test_thieu_anh_thi_khong_in_dai_trong(bai):
    k, _, _ = doi(bai, 0, "n22", "khung-chu", **TEN)
    giay = lambda q: ve(bai, dict(q, nen="#12c848")).getpixel((round(.69 * k["W"]), round(.06 * k["H"])))
    assert giay(k) != (0x12, 0xc8, 0x48) and giay(dt.khung_rieng(k, dt.ta_o(k)[:4])) == (0x12, 0xc8, 0x48)
