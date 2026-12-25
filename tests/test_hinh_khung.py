"""python3 -m pytest tests/test_hinh_khung.py"""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
import dan_trang as dt
import hinh


def trang(*hop):
    return dt.khung_rieng({"trang": 1, "W": 1080, "H": 1350, "mep": [], "khe": 10, "vung": (0, 0, 0, False)}, [{"h": list(h), "v": [0] * 4, "x": 0, "b": 0} for h in hop])


@pytest.mark.parametrize("dang", hinh.LE)
@pytest.mark.parametrize("hop", [(.1, .1, .9, .5), (.4, .05, .7, .95), (.1, .1, .2, .16)])
def test_moi_hinh_ve_duoc_va_giu_nguyen_khi_luu(dang, hop):
    k = dt.doi_dang(trang(hop), 0, dang)
    assert dt.khung_rieng(k, dt.ta_o(k))["o"] == k["o"]
    o = k["o"][0]
    (x0, y0, x1, y1), a = o["hop"], o["anh"]
    im = Image.new("RGB", (a[2] - a[0], a[3] - a[1]), "#12c848")
    the = hinh.the_anh(im, dang, x1 - x0, y1 - y0, (a[0] - x0, a[1] - y0), 0)
    assert the.size == (x1 - x0, y1 - y0) and the.getpixel((the.width // 2, the.height // 2)) == (0x12, 0xc8, 0x48, 255)


@pytest.mark.parametrize("dang,ngang,i", [("phim", True, 0), ("phimd", False, 1)])
def test_chia_khung_phim_thanh_dai_lien(dang, ngang, i):
    k = dt.chia_o(dt.doi_dang(trang((.1, .1, .9, .9)), 0, dang), 0, ngang)
    a, b = (o["hop"] for o in k["o"])
    assert a[i + 2] == b[i] and [o["dang"] for o in k["o"]] == [dang] * 2
    assert dt.dat_vien(k, [0], .05, False, "#000000")["o"] == k["o"]  # khung phim khong co vien rieng


def test_chi_mong_mau_trang_chi_khi_de_len_anh():
    k = dt.doi_dang(dt.doi_dang(trang((0, 0, 1, .6), (.5, .2, .9, .5), (.1, .7, .4, .9)), 1, "chi"), 2, "chi")
    assert [dt.vien_o(k, o)[2] for o in k["o"][1:]] == ["#ffffff", hinh.VANG]


def test_mat_lot_ngoai_vom():
    assert hinh.lot("vom", (0, 0, 100, 150), (0, 0, 20, 25)) and not hinh.lot("vom", (0, 0, 100, 150), (35, 30, 65, 70))
    assert not hinh.lot("vom", (0, 0, 100, 150), (2, 110, 30, 145))
