"""Mau phong su: giay va chu tren trang anh."""
import pytest
from PIL import Image, ImageChops, ImageStat

from test_mo_lai import ALBUM, BAI, CAROUSEL, anh, dung, luu, mo  # noqa: F401  (nap truoc: dat duong dan toi app)
import chu
import dan_trang as dt
import phan_tich
import viec

LOAI = list(chu.cac_loai("phong-su"))
O = {"p1": 4, "p2": 2, "p3": 6, "p4": 9, "p5": 3, "p6": 7, "p7": 10, "p8": 6, "p9": 8, "p11": 4, "p12": 4, "p13": 8, "p14": 5, "p15": 3, "p16": 4, "p17": 4, "p18": 6}


def doi(p, i, loai=None, kieu="phong-su", **chu_):
    p.sua_trang({"viec": "chu", "i": i, "kieu": kieu, **({"loai": loai} if loai else {}), "chu": chu_})
    return p.sp.trang[i]


@pytest.fixture()
def bai(anh, tmp_path):
    p = dung(anh, tmp_path, BAI)
    while len(p.sp.trang) > 1:  # de co anh chua dung
        p.sua_trang({"viec": "xoa-trang", "i": 1})
    return p


@pytest.mark.parametrize("nhan", (BAI, CAROUSEL, ALBUM), ids=("bai", "carousel", "album"))
@pytest.mark.parametrize("kieu, loai", [(k, l) for k in chu.TAI_CHO for l in chu.TAI_CHO[k]])
def test_luu_mo_lai(anh, tmp_path, nhan, kieu, loai):
    p = dung(anh, tmp_path, nhan)
    if kieu == "trang-doi" and nhan is BAI:
        with pytest.raises(viec.Loi):
            doi(p, 0, loai, kieu)
        return
    doi(p, 0, loai, kieu, **{"ps.tua": "Ngày vui", "ten.chinh": "Lan & Huy"})
    truoc = p.bo_cuc({})["trang"]
    q = mo(anh, luu(p))
    assert q.bo_cuc({})["trang"] == truoc
    assert [(o.get("lot"), o["den"]) for o in q.sp.trang[0][0]["o"]] == [(o.get("lot"), o["den"]) for o in p.sp.trang[0][0]["o"]]


def test_so_o(bai):
    for loai, n in O.items():
        assert doi(bai, 0, loai)[0]["n"] == n


def test_chu_theo_khi_doi_kieu(bai):
    doi(bai, 0, "p2", **{"ps.tua": "Hẹn", "ten.chinh": "Lan & Huy", "ten.phu": "25.12.2026"})
    k = bai.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang"}) and bai.sp.trang[0][0]
    assert (k["chu"]["l"], k["chu"]["d"]["ten.chinh"]) == ("ten", "Lan & Huy")
    k = doi(bai, 0)[0]
    assert k["chu"]["d"]["ps.tua"] == "Hẹn"


def test_tu_chon_loai_hop_so_anh(bai):
    n = bai.sp.trang[0][0]["n"]
    k = doi(bai, 0)[0]
    assert k["n"] == min(O.values(), key=lambda m: abs(m - n))


def test_mui_ten_doi_loai(bai):
    doi(bai, 0, LOAI[-1])
    bai.doi_khung({"i": 0, "toi": True})
    assert bai.sp.trang[0][0]["chu"]["l"] == LOAI[0]


def test_giay_tren_anh_nen_duoi_anh_nho(bai):
    k, _, _ = doi(bai, 0, "p2")
    im = dt.ve(k, [dict(a, path=a["path"]) for a in bai.sp.trang[0][1]], "#ffffff")
    diem = lambda x, y: im.getpixel((round(x * im.width), round(y * im.height)))
    assert diem(.1, .5) == (241, 237, 230)  # giay
    assert diem(.02, .5) != (241, 237, 230)  # anh nen lo ra
    assert ImageStat.Stat(im.crop(k["o"][1]["hop"])).stddev[0] > 0 and diem(.5, .45) != (241, 237, 230)  # anh nho nam tren giay


def test_anh_duoi_giay_khong_co_mat(bai):
    """Con anh khong co mat nguoi thi o nen phai lay anh do, ke ca khi trang dang co anh co mat."""
    mat = {"hop": [.4, .2, .6, .5], "huong": 0}
    for a in bai.kq["anh"]:
        a["mat"] = [mat]
    decor = bai.con_trong([], "")[-1]
    decor["mat"] = []
    for loai in ("p1", "p2", "p5"):
        bai.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang", "loai": "ten"})
        k, nhom, _ = doi(bai, 0, loai)
        assert k["o"][0]["nen"] and nhom[0] is decor


def test_so_thu_tu_di_theo_khung(bai):
    k, nhom, _ = doi(bai, 0, "p6")
    trang = dict(k, chu=dict(k["chu"], k="phong-su", l="p4"))
    co = dt.ve(k, nhom, "#ffffff")
    x, y = k["o"][0]["hop"][:2]
    cho = (x, y - round(.03 * k["W"]), x + round(.03 * k["W"]), y - 1)
    assert min(co.crop(cho).convert("L").getdata()) < 90
    assert min(dt.ve(trang, nhom, "#ffffff").crop(cho).convert("L").getdata()) == 255


def test_keo_mot_khung_giu_khung_nghieng(bai):
    """Khung nghieng thoi ra ngoai trang: keo khung khac thi cho cua no khong duoc doi."""
    k = doi(bai, 0, "p3")[0]
    qs = dt.ta_o(k)
    assert min(q["h"][0] for q in qs) < 0
    bai.sua_trang({"viec": "hinh", "i": 0, "o": [q["h"] for q in qs]})
    assert dt.ta_o(bai.sp.trang[0][0]) == qs


def test_dai_nghieng_canh_nhau_khong_tinh_la_che(bai):
    k = doi(bai, 0, "p3")[0]
    for i, o in enumerate(k["o"]):
        for q in k["o"][i + 1:]:
            assert dt._giao(o["hop"], dt._theo(o, q)) <= 4 * max(k["W"], k["H"])  # chi lech lam tron


def test_trang_doi_trai_ca_hai_trang(anh, tmp_path):
    p = dung(anh, tmp_path, ALBUM)
    k = doi(p, 0, "a1b", "trang-doi", **{"ps.tua": "Hẹn"})[0]
    assert k["n"] == 2 and k["o"][0]["hop"][2] < k["W"] / 2 < k["o"][1]["hop"][0]
    im, cu = (dt.ve(k, p.sp.trang[0][1], "#ffffff") for k in (k, dict(k, chu=dict(k["chu"], d={}))))
    x0, _, x1, _ = ImageChops.difference(im, cu).getbbox()
    assert abs((x0 + x1) / 2 / im.width - .75) < .02  # chu o giua trang phai


def test_carousel_mot_slide_sang_trang_doi(anh, tmp_path):
    p = dung(anh, tmp_path, CAROUSEL)
    i = next(i for i, (k, _, _) in enumerate(p.sp.trang) if k["trang"] != 2)
    assert doi(p, i, "s4", "trang-doi")[0]["trang"] == 2


def test_o_den_trang_san_va_nguoi_dung_doi_lai(bai):
    k, nhom, _ = doi(bai, 0, "p16")
    mau = lambda: ImageStat.Stat(dt.ve(k, nhom, "#ffffff", {}, bai.sp.den).crop(k["o"][0]["hop"]).convert("HSV")).mean[1]
    assert mau() < 20 and bai.bo_cuc({})["trang"][0]["o"][0]["den"] == "mem"
    bai.den({"tu": [0, 0], "kieu": "", "ca_trang": False})
    assert mau() > 20 and bai.bo_cuc({})["trang"][0]["o"][0]["den"] == ""


def test_chu_doc(bai):
    k, nhom, _ = doi(bai, 0, "x7", "cum-anh", **{"ps.tua": "Tiệc tối"})
    im, cu = (dt.ve(k, nhom, "#ffffff") for k in (k, dict(k, chu=dict(k["chu"], d={}))))
    x0, y0, x1, y1 = ImageChops.difference(im, cu).getbbox()
    assert y1 - y0 > 2 * (x1 - x0) and x1 < .28 * im.width and abs((y0 + y1) / 2 / im.height - .5) < .03


def test_xuat_khong_co_chu_mau(bai):
    k, nhom, _ = doi(bai, 0, "p4", **{"ten.phu": ""})  # ngay cua du an thi tu dien
    dau = (0, 0, k["W"], round(.15 * k["H"]))
    assert dt.ve(k, nhom, "#ffffff").crop(dau).getextrema() == ((255, 255),) * 3
    assert dt.ve(k, nhom, "#ffffff", nhap=True).crop(dau).getextrema() != ((255, 255),) * 3


def test_mat_bi_cat_thi_doi_cho_voi_o_khac(bai, monkeypatch):
    """Anh dau tien cua trang hop o dau nhat, nhung o do cat vao mat: phai sang o khac, khong duoc bo khoi trang."""
    dau, goc = bai.sp.trang[0][1][0], dt.cat_anh
    trong_goc = lambda o: o["hop"][0] < 300 and o["hop"][1] < 300

    def gia(a, o, tay=None):
        _, cat, _, phong = goc(a, o, tay)
        return (0 if a is dau else .5), cat, int(a is dau and trong_goc(o)), phong
    monkeypatch.setattr(dt, "cat_anh", gia)
    k, nhom, _ = doi(bai, 0, "p4")
    assert trong_goc(k["o"][0]) and nhom[0] is not dau and any(a is dau for a in nhom)


def test_ngay_du_an_tu_dien_ca_khi_mau_truoc_khong_co_ngay(bai):
    doi(bai, 0, "p1", **{"ps.tua": "Hẹn", "ten.chinh": "Lan & Huy"})
    d = doi(bai, 0, "p2")[0]["chu"]["d"]
    assert (d["ten.chinh"], d["ten.phu"]) == ("Lan & Huy", "24.12.2026")


def test_dai_cheo_khong_cat_mat_du_moi_anh_deu_co_mat(bai):
    """Moi o cua dai cheo deu phai du rong ben trong trang: anh co mat o giua thi o nao cung dat duoc."""
    for a in bai.kq["anh"]:
        a["mat"] = [{"hop": [.4, .3, .55, .5], "huong": 0}]
    k, nhom, _ = doi(bai, 0, "p3")
    assert [dt.cat_anh(a, o)[2] for a, o in zip(nhom, k["o"])] == [0] * 6


def test_nguoi_quay_lung_cung_duoc_giu_dau():
    """So do that cua Apple Vision tren mot anh chu re quay lung, co dau cui mat; app chi thay mot khuon mat nham rat nho o goc."""
    than = [[.108, .260, .410, .757], [.380, .389, .675, .703]]
    nham = [{"hop": [.941, .738, .960, .756], "huong": 0}]
    dau = phan_tich.dau_khuat(than, nham)
    assert [h[1] for h in dau] == [.260, .389]
    a = {"tl": .757, "w": 4000, "mat": nham, "tam": None}
    o = {"anh": [0, 0, 1000, 800], "tl": 1.25, "tranh": []}
    assert dt.cat_anh(a, o)[1][1] > .3 and not dt.cat_anh(a, o)[2]  # truoc day: cat mat dau ma khong bao
    x = dt.cat_anh(dict(a, dau=dau), o)
    assert x[1][1] <= .26 and not x[2]


def test_nguoi_da_thay_mat_thi_khong_tinh_dau_lan_nua():
    assert phan_tich.dau_khuat([[.04, .12, .77, 1]], [{"hop": [.43, .23, .79, .46]}]) == []


def test_nguoi_quay_lung_khong_phai_anh_decor():
    assert dt.co_nguoi({"mat": [], "dau": [[.1, .2, .4, .4]]}) and not dt.co_nguoi({"mat": []})


def test_nen_hoa_tiet(anh, tmp_path):
    """Mau hoa tiet dat nen rieng cho trang, nguoi dung doi duoc, bo phong cach thi nen di theo. Chu luon doc duoc tren nen moi."""
    p = dung(anh, tmp_path, BAI)
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "hoa-tiet", "loai": "d3d", "chu": {"ps.tua": "Ngày mình cưới"}})
    assert p.sp.trang[0][0]["nen"] == chu.NEN_HT["d3d"]
    p.sua_trang({"viec": "nen", "i": 0, "nen": "#ffffff"})
    p.sua_trang({"viec": "chu", "i": 0, "chu": {"ps.tua": "Hôm ấy"}})
    k, nhom, _ = p.sp.trang[0]
    assert k["nen"] == "#ffffff"
    khoi = [round(v) for v in chu._khoi(k, next(h for h in chu.cac_hinh(k["chu"]) if h["loai"] == "chu"))]
    assert min(dt.ve(k, nhom, "#ffffff").crop(khoi).convert("L").tobytes()) < 80  # chu kem doi sang chu toi
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "phong-su", "loai": "p4"})
    assert not p.sp.trang[0][0].get("nen")
