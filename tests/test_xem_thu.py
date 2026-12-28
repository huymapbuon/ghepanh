"""Man hinh Dan trang: the kieu ve truoc bang anh that, doi bo cuc giu kieu, trang chu ve lai trang hinh, tu lam dep."""
import io
import json

import pytest
from PIL import Image

from test_mo_lai import ALBUM, BAI, CAROUSEL, anh, dung  # noqa: F401  (nap truoc: dat duong dan toi app)
from test_giu_anh import ten, trang_co
import chu
import dan_trang as dt
import viec

PHONG = [q["id"] for q in dt.PHONG]
KIEU = [k for k in chu.KIEU if k not in chu.AN]


def ma(p, i=0):
    return p.ma_bo_cuc(*p.sp.trang[i][:2])


def hinh(b):
    return Image.open(io.BytesIO(b))


def dau_vet(p):
    return json.dumps([[ma(p, i) for i in range(len(p.sp.trang))], p.sp.den, p.sp.cat, sorted(p.sp.tach)], sort_keys=True)


@pytest.mark.parametrize("nhan", (BAI, CAROUSEL, ALBUM), ids=("bai", "carousel", "album"))
def test_xem_thu_dung_voi_ket_qua_va_khong_doi_gi(anh, tmp_path, nhan):
    p = trang_co(dung(anh, tmp_path, nhan), 2)
    viec = [{"viec": "phong", "phong": m, "cho": "trang"} for m in PHONG] + [{"viec": "chu", "kieu": m} for m in KIEU if m != "trang-doi" or nhan is not BAI]
    for d in viec:
        cu = dau_vet(p)
        thu = hinh(p.hinh_thu(0, {"m": ma(p), "c": 300, "d": d}))
        assert dau_vet(p) == cu, d
        assert max(thu.size) <= 300
        p.sua_trang(dict(d, i=0))
        that = hinh(p.hinh_thu(0, {"m": ma(p), "c": 300}))
        assert that.size == thu.size and that.tobytes() == thu.tobytes(), d
        p.sua_trang({"viec": "phong", "phong": "tron", "cho": "trang", "i": 0})


def test_xem_thu_khung_va_trang_da_doi(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 2)
    m = ma(p)
    tron, tem = (hinh(p.hinh_thu(0, {"m": m, "c": 200, "o": 1, "d": {"viec": "dang", "s": 1, "dang": q}})) for q in ("", "tem"))
    assert tron.size == tem.size and abs(tron.size[0] - tron.size[1]) <= 1 and tron.tobytes() != tem.tobytes()
    p.sua_trang({"viec": "phong", "phong": "polaroid", "cho": "trang", "i": 0})
    with pytest.raises(KeyError):  # giao dien xin the cua trang da doi roi: may chu bao khong co, khong ve nham
        p.hinh_thu(0, {"m": m, "c": 200})


@pytest.mark.parametrize("phong", [m for m in PHONG if m != "tron"])
def test_doi_bo_cuc_giu_kieu(anh, tmp_path, phong):
    p = trang_co(dung(anh, tmp_path, BAI), 2)
    la = lambda: (dt.phong_cua(*p.sp.trang[0][:2], p.sp.den) or {}).get("id")
    p.sua_trang({"viec": "phong", "phong": phong, "cho": "trang", "i": 0})
    assert la() == phong
    p.sua_trang({"viec": "them", "i": 0})
    assert len(ten(p)) == 3 and la() == phong
    p.sua_trang({"viec": "bot", "i": 0, "s": 2})
    assert len(ten(p)) == 2 and la() == phong
    khac = next(q for q in p.mau({"i": 0})["ds"] if q["id"] != p.mau({"i": 0})["dang"])
    p.sua_trang({"viec": "mau", "i": 0, "khung": khac["id"]})
    assert la() == phong and p.mau({"i": 0})["dang"] == khac["id"]


def test_trang_chu_ve_lai_trang_hinh_va_nho_chu(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 3)
    goc, khung = ten(p), [o["hop"] for o in p.sp.trang[0][0]["o"]]
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang"})
    p.sua_trang({"viec": "chu", "i": 0, "chu": {"ten.chinh": "Nhân & Thu"}})
    p.sua_trang({"viec": "phong", "phong": "tron", "cho": "trang", "i": 0})
    k = p.sp.trang[0][0]
    assert not k.get("chu") and ten(p) == goc and [o["hop"] for o in k["o"]] == khung
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "dien-anh"})
    assert "Nhân & Thu" in json.dumps(p.sp.trang[0][0]["chu"], ensure_ascii=False)


def test_trang_trang_khong_mang_theo_chu(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 1)
    p.sua_trang({"viec": "chu", "i": 0, "kieu": "thoi-trang"})
    p.sua_trang({"viec": "chu-them", "i": 0, "s": "Chữ thêm"})
    r = p.sua_trang({"viec": "trang-trang", "i": 0})
    k, nhom, _ = p.sp.trang[r["o_trang"]]
    assert r["o_trang"] == 1 and nhom == [] and not k.get("chu") and not k.get("them")


def test_lam_dep_moi_trang(anh, tmp_path):
    p = dung(anh, tmp_path, BAI)
    p.sua_trang({"viec": "chu", "i": 1, "kieu": "bia-sach"})
    cu, chu1 = [set(ten(p, i)) for i in range(len(p.sp.trang))], p.sp.trang[1][0]["chu"]
    goi = [p.goi_y_kieu(i)[0] for i in range(len(p.sp.trang))]
    p.sua_trang({"viec": "lam-dep", "i": 0})
    assert p.sp.trang[1][0]["chu"] == chu1  # trang nguoi dung da dat chu thi giu nguyen
    for i, (k, nhom, _) in enumerate(p.sp.trang):
        assert cu[i] <= set(ten(p, i))
        if i != 1:
            assert goi[i] == (("chu", k["chu"]["k"]) if k.get("chu") else ("phong", dt.phong_cua(k, nhom, p.sp.den)["id"]))


def test_ba_goi_y_khac_nhau(anh, tmp_path):
    p = dung(anh, tmp_path, BAI)
    p.sua_trang({"viec": "trang-trang", "i": 0})
    for i in range(len(p.sp.trang)):
        ds = p.mau({"i": i})["goi_y"]
        assert len(ds) == 3 == len({tuple(x) for x in ds}) and all(m in (PHONG if l == "phong" else KIEU) for l, m in ds)


def test_doi_hinh_thi_den_trang_theo_kieu_trang(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 2)
    p.sua_trang({"viec": "them-trang", "i": 0})
    p.sua_trang({"viec": "phong", "phong": "tap-chi", "cho": "trang", "i": 0})
    la = lambda i: (dt.phong_cua(*p.sp.trang[i][:2], p.sp.den) or {}).get("id")
    so = {a["ten"]: j for j, a in enumerate(p.kq["anh"])}
    cu = ten(p)[0]
    dung_roi = {a["ten"] for a in p.sp.dung}
    p.doi_anh({"tu": [0, 0], "anh": next(j for t, j in so.items() if t not in dung_roi)})  # hinh moi tu dai anh
    assert la(0) == "tap-chi" and not p.sp.den.get(cu)
    a, b = ten(p)[0], ten(p, 1)[0]
    p.doi_anh({"tu": [0, 0], "anh": so[b]})  # doi cho voi hinh o trang mau
    assert ten(p)[0] == b and ten(p, 1)[0] == a and la(0) == "tap-chi" and not p.sp.den.get(a)


def test_hinh_da_chinh_den_trang_rieng_khong_bi_doi(anh, tmp_path):
    p = trang_co(dung(anh, tmp_path, BAI), 2)
    a = ten(p)[0]
    p.dat_den(p.sp.trang[0][1][0], "am")
    p.sua_trang({"viec": "them", "i": 0})
    assert p.sp.den[a] == "am"


def test_xoa_trong_o_thu_muc_thi_ve_mac_dinh(anh, tmp_path, monkeypatch):
    """Xoa trong o thu muc nguon thi app hieu la chua chon, khong ghi thanh dau cham."""
    monkeypatch.setattr(viec, "luu_cd", lambda cd: None)  # khong ghi vao cai dat that
    cd = dict(viec.MAC_DINH, thu_muc_anh=str(tmp_path), thu_muc_ra=str(tmp_path))
    viec.sua_cd(cd, "thu_muc_anh", "  ")
    viec.sua_cd(cd, "thu_muc_ra", "")
    assert cd["thu_muc_anh"] == "" and cd["thu_muc_ra"] == viec.MAC_DINH["thu_muc_ra"]
    with pytest.raises(viec.Loi):
        viec.sua_cd(cd, "thu_muc_anh", str(tmp_path / "khong-co"))
