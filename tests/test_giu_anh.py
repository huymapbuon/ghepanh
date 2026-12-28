"""Doi phong cach thi anh cua trang van con, anh dang chon duoc giu truoc."""
import pytest

from test_mo_lai import ALBUM, BAI, CAROUSEL, anh, dung  # noqa: F401  (nap truoc: dat duong dan toi app)
import chu
import dan_trang as dt

KIEU = [k for k in chu.KIEU if k not in chu.AN]


def ten(p, i=0):
    return [a["ten"] for a in p.sp.trang[i][1]]


def trang_co(p, n):
    """So thu tu trang dau tien co dung n anh, sau khi bot trang cuoi de co anh chua dung."""
    while len(p.sp.trang) > 1:
        p.sua_trang({"viec": "xoa-trang", "i": 1})
    while len(ten(p)) > n:
        p.sua_trang({"viec": "bot", "i": 0, "s": 0})
    while len(ten(p)) < n:
        p.sua_trang({"viec": "them", "i": 0})
    return p


@pytest.mark.parametrize("nhan", (BAI, CAROUSEL, ALBUM), ids=("bai", "carousel", "album"))
@pytest.mark.parametrize("kieu", KIEU)
def test_trang_mot_anh_giu_dung_anh(anh, tmp_path, nhan, kieu):
    if kieu == "trang-doi" and nhan is BAI:
        return
    p = trang_co(dung(anh, tmp_path, nhan), 1)
    cu, so = ten(p), len(p.sp.trang)
    p.sua_trang({"viec": "chu", "i": 0, "kieu": kieu})
    assert len(p.sp.trang) == so and set(cu) <= set(ten(p))


@pytest.mark.parametrize("s", (0, 1, 2))
@pytest.mark.parametrize("kieu", KIEU)
def test_anh_dang_chon_duoc_giu(anh, tmp_path, kieu, s):
    if kieu == "trang-doi":
        return
    p = trang_co(dung(anh, tmp_path, BAI), 3)
    chon = ten(p)[s]
    p.sua_trang({"viec": "chu", "i": 0, "kieu": kieu, "s": s})
    assert chon in ten(p) and len(set(ten(p))) == len(ten(p))


def test_doi_qua_lai_van_ra_anh_goc(anh, tmp_path):
    """Qua mau mot anh, mau khong co anh, mau nhieu anh roi ve: anh goc cua trang khong bi thay."""
    p = trang_co(dung(anh, tmp_path, BAI), 2)
    goc = ten(p)
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "dien-anh", "s": 1})
    assert ten(p) == [goc[1]]
    p.sua_trang({"viec": "chu", "i": 0, "loai": "chuong"})
    assert ten(p) == []
    p.sua_trang({"viec": "chu", "i": 0, "chu": {"chuong.chinh": "Ngày vui"}})
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "phong-su", "loai": "p3"})
    assert set(goc) <= set(ten(p)) and len(ten(p)) == 6
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang", "loai": "ten"})
    assert ten(p) == [goc[1]]


def test_khong_co_cho_cho_anh_thi_sang_loai_co_anh(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 1)
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thuc-don"})
    assert p.sp.trang[0][0]["chu"]["l"] == "chu" and len(ten(p)) == 1
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "bao-in"})  # di qua Thuc don roi thi van ve trang ten
    assert p.sp.trang[0][0]["chu"]["l"] == "ten" and len(ten(p)) == 1
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang", "loai": "ten", "chu": {"ten.chinh": "Lan & Huy"}})
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thuc-don"})  # da go ten thi giu trang ten
    assert p.sp.trang[0][0]["chu"]["l"] == "ten"


@pytest.mark.parametrize("q", [q for q in dt.PHONG if q["id"] != "tron"], ids=lambda q: q["id"])
def test_phong_cach_doi_ca_anh_lon_lan_anh_nho(q):
    tron = {**dt._KHONG}
    assert q["chinh"] != tron and q["nho"] != tron


def test_khung_nhieu_o_hon_so_anh_goi_y(tmp_path):
    """Trang hoai co tren carousel 3 trang co 36 o, nhieu hon 24 anh goi y: khong duoc bao loi."""
    from PIL import Image
    nguon = tmp_path / "anh"
    nguon.mkdir()
    for i in range(45):
        Image.effect_noise((75, 50), 60).resize((600, 400)).convert("RGB").save(nguon / f"a{i:02}.jpg")
    p = dung(nguon, tmp_path, CAROUSEL)
    k = dt.khung_nen({"trang": 3}, p.sp.ds)
    p.sp.trang[:] = [(k, p.kq["anh"][:k["n"]], p.sp.trang[0][2])]
    p.sua_trang({"viec": "hoai-co", "i": 0, "loai": "n23"})
    assert len(set(ten(p))) == len(ten(p)) >= 24
