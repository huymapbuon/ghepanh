"""Chu nguoi dung tu them va thu tu lop cua anh, chu."""
import json

import pytest
from PIL import Image, ImageChops

from test_mo_lai import ALBUM, BAI, CAROUSEL, anh, dung, luu, mo  # noqa: F401  (nap truoc: dat duong dan toi app)
from test_phong_su import bai, doi  # noqa: F401
import chu
import chu_them as ct
import dan_trang as dt
import viec


def ve(p, i=0, nhap=False):
    k, nhom, _ = p.sp.trang[i]
    return dt.ve(k, nhom, "#ffffff", nhap=nhap)


def khac(a, b):
    """Muc lech lon nhat giua hai trang."""
    return max(m for _, m in ImageChops.difference(a, b).getextrema())


def lam(p, viec_, i=0, **d):
    kq = p.sua_trang({"viec": viec_, "i": i, **d})
    json.dumps(kq)
    return kq


def lop(p, i=0):
    return [q["id"] for q in p.cac_lop(p.sp.trang[i][0])]


def nhieu_anh(p, n=2):
    return next(i for i, (k, _, _) in enumerate(p.sp.trang) if k["n"] >= n and not k.get("chu"))


@pytest.fixture
def moi(anh, tmp_path):
    return dung(anh, tmp_path, BAI)


def test_them_go_xoa(moi):
    i = nhieu_anh(moi)
    goc = ve(moi, i)
    ma = lam(moi, "chu-them", i)["o_lop"]
    assert lop(moi, i)[0] == ma
    assert khac(goc, ve(moi, i)) == 0  # chua go thi khong xuat, chi thay o ban xem truoc
    assert khac(goc, ve(moi, i, True)) > 40
    lam(moi, "chu-sua", i, id=ma, d={"s": "Đức & Nguyệt", "co": 12, "m": "#ff0000"})
    assert khac(goc, ve(moi, i)) > 40
    hai = lam(moi, "lop-nhan", i, id=ma)["o_lop"]
    assert hai != ma and lop(moi, i)[:2] == [hai, ma]
    lam(moi, "lop-xoa", i, id=ma), lam(moi, "lop-xoa", i, id=hai)
    assert khac(goc, ve(moi, i)) == 0


def test_toi_da_100(moi):
    for _ in range(ct.TOI_DA):
        moi.sp.trang[0] = (moi.sua_lop(moi.sp.trang[0][0], {"viec": "chu-them", "s": "a"})[0], *moi.sp.trang[0][1:])
    with pytest.raises(viec.Loi):
        lam(moi, "chu-them")
    with pytest.raises(viec.Loi):
        lam(moi, "lop-nhan", id="t1")


def test_du_lieu_xau():
    t = {"id": "t1", "s": "a", "x": .5, "y": .5, "w": 50, "co": 9, "f": "KhongCo", "m": "#000000", "z": 0}
    assert ct.sach(t)["f"] == chu.COR
    assert ct.sach({**t, "f": chu.COR, "co": 1e9, "la": 1}) == {**t, "f": chu.COR, "co": 120}
    for xau in ({"m": "red"}, {"x": float("nan")}, {"uon": "xoan"}, {"can": "z"}, {"vien": "x"}):
        with pytest.raises(viec.Loi):
            ct.sach({**t, **xau})


@pytest.mark.parametrize("uon", ct.UON)
@pytest.mark.parametrize("s", ["Đ", "Mãi bên nhau, Đức & Nguyệt", "hai\ndòng", "x" * 40, "  "])
def test_uon_chu(uon, s):
    k = {"trang": 1, "W": 540, "H": 675, "mep": [], "khe": 5, "vung": (0, 0, 0, False), "o": [], "n": 0}
    for them in ({}, {"g": 30, "nguoc": 1, "lech": .3, "gian": .2}, {"do": -100, "cao": .5, "bong": "khoi", "vien": "#ffffff"}, {"bong": "mem", "hoa": 1, "toi": 1, "mo": .5, "do": 0}):
        t = ct.sach({"id": "t1", "s": s, "x": .5, "y": .3, "w": 40, "co": 8, "f": chu.COR, "m": "#000000", "z": 0, **them, "uon": uon})
        to = Image.new("RGB", (540, 675), "white")
        ct.ve(to, k, t)
        assert (khac(to, Image.new("RGB", to.size, "white")) > 60) == bool(s.strip())
        assert ct.hinh_chu(k, t).size[0] > 0


def test_doi_cho_theo_kho():
    """Xem truoc va ban xuat giong nhau: cung cho xuong dong, cung ti le."""
    t = ct.sach({"id": "t1", "s": "Mãi bên nhau, Đức & Nguyệt", "x": .5, "y": .3, "w": 40, "co": 8, "f": chu.COR, "m": "#000000", "z": 0, "uon": "cong"})
    k = {"trang": 1, "W": 1080, "H": 1350, "mep": [], "khe": 5, "vung": (0, 0, 0, False)}
    a, b = ct.hinh_dang(k, t), ct.hinh_dang(dict(k, W=4320, H=5400), t)
    assert [a[m] for m in "xywh"] == pytest.approx([b[m] for m in "xywh"], abs=1e-6)


def test_thu_tu_anh(moi):
    """Dua anh duoi len tren: cho hai anh de nhau phai hien anh do."""
    i = nhieu_anh(moi)
    k, nhom, tab = moi.sp.trang[i]
    qs = dt.ta_o(k)
    qs[0]["h"], qs[1]["h"] = [.1, .1, .6, .6], [.3, .3, .9, .9]
    moi.sp.trang[i] = (dt.khung_rieng(k, qs), nhom, tab)
    hop = [round(v * c) for v, c in zip((.3, .3, .6, .6), (k["W"], k["H"]) * 2)]
    truoc = ve(moi, i).crop(hop)
    ds = lop(moi, i)[::-1]
    ds.remove("a0")
    lam(moi, "lop-thu-tu", i, ds=ds + ["a0"])
    assert lop(moi, i)[0] == "a0" and moi.sp.trang[i][1] == nhom  # so o cua anh giu nguyen
    sau = ve(moi, i).crop(hop)
    assert khac(truoc, sau) > 20
    a0 = Image.new("RGB", (k["W"], k["H"]))
    dt._dan_anh(a0, k, moi.sp.trang[i][0]["o"][0], dt._nap_o((nhom[0], moi.sp.trang[i][0]["o"][0], None, "", 1)), 0)
    assert khac(sau, a0.crop(hop)) == 0
    assert moi.sp.trang[i][0]["o"][1]["tranh"] and dt.loai_o(moi.sp.trang[i][0])[0] == "nho"
    with pytest.raises(viec.Loi):
        lam(moi, "lop-thu-tu", i, ds=ds)


def test_chu_duoi_anh_va_an_khoa(moi):
    i = nhieu_anh(moi)
    goc = ve(moi, i)
    ma = lam(moi, "chu-them", i, s="M", kieu={"co": 60, "w": 90})["o_lop"]
    co = ve(moi, i)
    lam(moi, "lop-an", i, id=ma, bat=True)
    assert khac(goc, ve(moi, i)) == 0
    lam(moi, "lop-an", i, id=ma, bat=False)
    assert khac(co, ve(moi, i)) == 0
    lam(moi, "lop-khoa", i, id="a0", bat=True), lam(moi, "lop-an", i, id="a0", bat=True)
    q = next(q for q in moi.cac_lop(moi.sp.trang[i][0]) if q["id"] == "a0")
    assert q["an"] and q["khoa"]
    x0, y0, x1, y1 = moi.sp.trang[i][0]["o"][0]["hop"]
    assert ve(moi, i).getpixel((x0 + 2, y0 + 2)) == (255, 255, 255)
    lam(moi, "lop-an", i, id="a0", bat=False)
    lam(moi, "lop-thu-tu", i, ds=[ma, *(m for m in lop(moi, i)[::-1] if m != ma)])
    k = moi.sp.trang[i][0]
    duoi, khung = ve(moi, i), k["o"][0]["hop"]
    assert khac(duoi.crop(khung), goc.crop(khung)) == 0  # anh che chu


CAC_MAU = [(m, l) for m, v in chu.TAI_CHO.items() for l in v if m != "trang-doi"] + [(m, l) for m in chu.KIEU if m not in chu.TAI_CHO and m not in chu.AN for l in chu.LOAI]


@pytest.mark.parametrize("kieu,loai", CAC_MAU)
def test_tach_chu_cua_mau(bai, kieu, loai):
    """Cham vao chu cua mau la no thanh lop rieng: hinh khong duoc doi."""
    doi(bai, 0, loai, kieu)
    k = bai.sp.trang[0][0]
    for m, _, mau in chu.cac_truong(kieu, loai):
        lam(bai, "chu", chu={m: mau})
    co = ve(bai)
    for m in ct.doi_duoc(k):
        lam(bai, "chu-sua", id="m" + m, d={})
        assert "m" + m not in lop(bai)
    assert ve(bai).size == co.size
    lech = ImageChops.difference(co, ve(bai)).convert("L").point(lambda v: 255 * (v > 60))
    assert sum(1 for v in lech.tobytes() if v) < .002 * co.width * co.height


def test_chu_mau_xoa_roi_doi_mau(bai):
    doi(bai, 0, "ten", "thoi-trang", **{"ten.chinh": "Lan & Huy", "ten.phu": "1.1.2027"})
    lam(bai, "lop-xoa", id="mten.phu")
    assert "mten.phu" not in lop(bai) and "ten.phu" not in [t["ma"] for t in bai.chu_trang(bai.sp.trang[0][0])["truong"]]
    ma = lam(bai, "chu-sua", id="mten.chinh", d={"co": 9})["o_lop"]
    lam(bai, "chu", chu={"ten.phu": "x"})  # go chu khong lam chu da xoa hien lai
    assert not {"mten.phu", "mten.chinh"} & set(lop(bai))
    lam(bai, "chu", kieu="bia-sach")
    assert "mten.phu" in lop(bai) and "mten.chinh" not in lop(bai) and ma in lop(bai)


def test_chong_lop_dinh_voi_mau(bai):
    k = dict(bai.sp.trang[0][0])
    moi_ = dt.khung_chu(k, {"k": "lop", "l": "tua", "d": {}})
    bai.sp.trang[0] = (dt.khung_rieng(moi_, dt.ta_o(moi_)[:1]), bai.sp.trang[0][1][:1], bai.sp.trang[0][2])
    lam(bai, "chu-them", s="a")
    ds = bai.cac_lop(bai.sp.trang[0][0])
    assert [q["dinh"] for q in ds[1:]] == [True] * (len(ds) - 1) and ds[-1]["id"] == "a0"
    with pytest.raises(viec.Loi):
        lam(bai, "chu-sua", id="mlop.chinh", d={"co": 5})
    ve(bai)


@pytest.mark.parametrize("nhan", [ALBUM, BAI, CAROUSEL], ids=["album", "bai", "carousel"])
def test_mo_lai_va_doi_khung(anh, tmp_path, nhan):
    p = dung(anh, tmp_path, nhan)
    i = nhieu_anh(p)
    ma = lam(p, "chu-them", i, s="Mãi bên nhau", x=.3, y=.3)["o_lop"]
    lam(p, "chu-sua", i, id=ma, d={"uon": "cong", "g": 12})
    ds = lop(p, i)[::-1]
    lam(p, "lop-thu-tu", i, ds=[ds[1], ds[0], *ds[2:]])
    lam(p, "lop-khoa", i, id="a0", bat=True)
    co, lop_cu = ve(p, i), lop(p, i)
    q = mo(anh, luu(p))
    assert lop(q, i) == lop_cu and khac(co, ve(q, i)) == 0 and q.sp.trang[i][0]["o"][0]["khoa"]
    q.doi_khung({"i": i, "toi": True})  # khung mau khac: chu van con, va nam tren
    assert lop(q, i)[0] == ma
    lam(q, "bot", i, s=0)
    assert ma in lop(q, i)
    q.cd["le_mm"] = 9
    q.cap_nhat(q.sp)
    assert any(t["id"] == ma for k, _, _ in q.sp.trang for t in k.get("them", ()))


def test_hoan_tac(moi):
    d = {"nhan": dict(moi.sp.nhan), "chon": range(len(moi.kq["anh"])), "cu": False, "buoc": 3}
    moi.ghi_buoc(d)
    ma = lam(moi, "chu-them", s="a")["o_lop"]
    moi.ghi_buoc(d)
    moi.hoan_tac({"toi": False})
    assert ma not in lop(moi)
    moi.hoan_tac({"toi": True})
    assert ma in lop(moi)


def test_xuat_bao_lop_an(moi, tmp_path):
    lam(moi, "chu-them"), lam(moi, "chu-them", s="b")
    lam(moi, "lop-an", id="t2", bat=True)
    dong, n = dt.xuat(moi.sp.trang[:1], "bai-dang", tmp_path, moi.cd)
    assert n >= 2 and sum("CHECK" in d for d in dong) >= 2


def test_xem_chu_khong_luu(moi):
    ma = lam(moi, "chu-them", s="abc")["o_lop"]
    truoc = repr(moi.sp.trang[0][0])
    assert moi.xem_chu({"i": 0, "id": ma, "d": {"co": 20}})["anh"] and repr(moi.sp.trang[0][0]) == truoc
    v = moi.bo_cuc({})["trang"][0]["ma"]
    assert moi.hinh("xem", 0, v) != moi.hinh("xem", 0, f"{v}~{ma}")


def test_moi_font_deu_co_nhom():
    co = {f for _, _, ds in ct.bo_font() for f in ds}
    assert co <= ct.cac_font() and not ct.cac_font() - co


@pytest.mark.parametrize("uon", [u for u in ct.UON if u])
def test_doi_hinh_uon_thi_chu_nam_gon_trong_trang(uon):
    k = {"W": 1080, "H": 1350, "trang": 1, "vung": (0, 0, 0, 0)}
    t = ct.sach({"id": "t1", "s": "Mãi bên nhau, Đức & Nguyệt, trọn một đời", "x": .7, "y": .8, "w": 60, "co": 14, "f": "Cormorant300.ttf", "m": "#000000", "z": 1, "uon": uon})
    x, y, w, h = ct.bo_tri(k, ct.vua_trang(k, t))[0]
    assert x >= -1 and y >= -1 and x + w <= k["W"] + 1 and y + h <= k["H"] + 1
