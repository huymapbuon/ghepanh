"""Luu du an roi mo lai: moi thu phai y nguyen.   python3 -m pytest tests"""
import json
import os
import random
import sys
import tempfile
import time
from pathlib import Path

os.environ["GHEPANH_HOME"] = tempfile.mkdtemp()  # dat truoc khi nap app, de khong dung vao ~/.twofold that
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import pytest
from PIL import Image

import cua_so
import dan_trang as dt
import viec

ALBUM = {"mang": "album", "nen_tang": "", "kho": "25x35", "loai": "bai-dang", "sat_mep": False}  # giao dien gui loai bai-dang ca khi lam album
BAI = {"mang": "social", "nen_tang": "", "kho": "1080x1350", "loai": "bai-dang", "sat_mep": False}
CAROUSEL = dict(BAI, loai="carousel")


@pytest.fixture(scope="module")
def anh(tmp_path_factory):
    d = tmp_path_factory.mktemp("anh")
    random.seed(3)
    for i in range(18):
        im = Image.effect_noise((75, 50) if i % 3 else (50, 75), 60).resize((600, 400) if i % 3 else (400, 600)).convert("RGB")
        Image.blend(im, Image.new("RGB", im.size, tuple(random.randint(60, 220) for _ in "rgb")), .7).save(d / f"a{i:02}.jpg")
    return d


def doi(p):
    het = time.time() + 60
    while p.viec["dang"]:
        assert time.time() < het, "tac vu chay qua lau"
        time.sleep(.02)
    assert not p.viec["loi"], p.viec["loi"]


def phien(anh, ra):
    p = cua_so.Phien()
    p.cd.update(thu_muc_anh=str(anh), thu_muc_ra=str(ra))
    return p


def dung(anh, ra, *nhan):
    """Du an moi voi cac san pham trong nhan."""
    p = phien(anh, ra)
    p.loc({"so_anh": 18, "gemini": False, "ten": "Thu", "ngay": "2026-12-24"})
    doi(p)
    for n in nhan:
        p.dan({**n, "chon": range(len(p.kq["anh"]))})
        doi(p)
    return p


def luu(p, moc=None):
    p.luu({"nhan": dict(p.sp.nhan), "chon": range(len(p.kq["anh"])), "cu": False, "buoc": 3, "moc": moc, "tu_dong": False})
    return p.f


def mo(anh, f):
    p = phien(anh, f.parent.parent)
    p.mo_du_an({"file": str(f)})
    doi(p)
    return p


def sua_khung(p, i=0):
    """Nhu nguoi dung keo goc khung dau tien cua trang i."""
    k, nhom, tab = p.sp.trang[i]
    qs = dt.ta_o(k)
    h = qs[0]["h"]
    qs[0]["h"] = [h[0], h[1], h[2] - .05, h[3] - .05]
    p.sp.trang[i] = (dt.khung_rieng(k, qs), nhom, tab)


def xem(p):
    return {ten: (sp.loai, sp.cat, [(k["id"], k["trang"], k["W"], k["H"], [o["hop"] for o in k["o"]], [a["ten"] for a in nhom], tab, k.get("chu")) for k, nhom, tab in sp.trang]) for ten, sp in p.ban.items()}


def sua_file(f, ham):
    """Doi cac san pham trong file save, ke ca trong lich su."""
    d = json.loads(f.read_text(encoding="utf-8"))
    for t in [d["hien_tai"], *(m["trang_thai"] for m in d["lich_su"])]:
        for s in t["san_pham"].values():
            ham(s)
    f.write_text(json.dumps(d), encoding="utf-8")


def ghi_loai_nhu_ban_1_0(s):
    if s["mang"] == "album":
        s["loai"] = "bai-dang"


@pytest.mark.parametrize("khung_sua", [False, True], ids=["khung co san", "khung tu sua"])
@pytest.mark.parametrize("nhan", [ALBUM, BAI, CAROUSEL], ids=["album", "bai dang", "carousel"])
def test_luu_roi_mo_lai_y_nguyen(anh, tmp_path, nhan, khung_sua):
    p = dung(anh, tmp_path, nhan)
    if khung_sua:
        sua_khung(p)
    p.sp.cat[p.sp.trang[0][1][0]["ten"]] = [.4, .6, 1.5]
    p.sua_trang({"viec": "trang-chu", "i": 0, "kieu": "thoi-trang", "loai": "loi", "chu": {"loi.chinh": "Lời hứa"}})
    assert xem(mo(anh, luu(p))) == xem(p)


def test_file_ghi_dung_loai_album(anh, tmp_path):
    f = luu(dung(anh, tmp_path, ALBUM))
    assert [s["loai"] for s in json.loads(f.read_text(encoding="utf-8"))["hien_tai"]["san_pham"].values()] == ["album"]


@pytest.mark.parametrize("khung_sua", [False, True], ids=["khung co san", "khung tu sua"])
def test_file_ban_1_0_mo_dung(anh, tmp_path, khung_sua):
    p = dung(anh, tmp_path, BAI, ALBUM)
    if khung_sua:
        sua_khung(p)
    f = luu(p)
    sua_file(f, ghi_loai_nhu_ban_1_0)
    assert xem(mo(anh, f)) == xem(p)


def test_lich_su_va_hoan_tac_giu_trang_doi(anh, tmp_path):
    p = dung(anh, tmp_path, ALBUM)
    f, cu = luu(p, "Moc"), xem(p)
    sua_file(f, ghi_loai_nhu_ban_1_0)
    p = mo(anh, f)
    buoc = {"nhan": dict(p.sp.nhan), "chon": range(len(p.kq["anh"])), "cu": False, "buoc": 3}
    p.ghi_buoc(buoc)
    sua_khung(p)
    p.ghi_buoc(buoc)
    p.hoan_tac({"toi": False})
    assert xem(p) == cu
    sua_khung(p)
    p.quay_lai({"luc": p.so["lich_su"][0]["luc"], "viec": "Moc"})
    assert xem(p) == cu


def test_album_ban_1_0_da_mo_sai_roi_luu_de(anh, tmp_path):
    """Ban 1.0 mo album thanh trang don, nguoi dung sua mot khung roi luu. Bo cuc cu da mat, nhung van phai mo duoc, thanh trang doi, du anh."""
    p = dung(anh, tmp_path, ALBUM)
    don = dt.nap_khung("bai-dang", viec.tim_kho("album", "", "25x35"), dict(p.cd, sat_mep=False))
    p.sp.trang = [(*dt.khung_vua({"trang": 1}, nhom, don), tab) for _, nhom, tab in p.sp.trang]
    f, sp = luu(p), p.sp

    def sua_mot_khung(s):
        s["bo_cuc"][0] = [dt.TU, *s["bo_cuc"][0][1:3], dt.ta_o(sp.trang[0][0]), 1]
    sua_file(f, ghi_loai_nhu_ban_1_0)
    sua_file(f, sua_mot_khung)
    q = mo(anh, f)
    assert {k["trang"] for k, _, _ in q.sp.trang} == {2}
    ten = lambda s: [sorted(a["ten"] for a in nhom) for _, nhom, _ in s.trang]
    assert ten(q.sp) == ten(sp)


def test_nen_rieng_cua_trang_di_theo_trang(anh, tmp_path):
    """Dat nen rieng cho mot trang: doi mau bo cuc, them bot anh, doi le, luu va mo lai deu con; trang khac dung nen chung."""
    nen = "sen " + " ".join(dt.hoa.DS["sen"]["bo"][0])
    p = dung(anh, tmp_path, BAI)
    cac = lambda p: [k.get("nen", "") for k, _, _ in p.sp.trang]
    n = len(p.sp.trang)
    p.sua_trang({"viec": "nen", "i": 1, "nen": nen})
    dung_cho = [nen if i == 1 else "" for i in range(n)]
    assert cac(p) == dung_cho
    p.doi_khung({"i": 1, "toi": True})
    p.sua_trang({"viec": "mau", "i": 1, "khung": p.mau({"i": 1})["ds"][0]["id"]})
    p.sua_trang({"viec": "bot", "i": 1, "s": 0})
    p.sua_trang({"viec": "them", "i": 1})
    assert cac(p) == dung_cho
    p.cai_dat({"khoa": "le_mm", "gia_tri": "9"})
    p.cap_nhat(p.sp)
    assert cac(p) == dung_cho
    q = mo(anh, luu(p))
    assert cac(q) == dung_cho and not any("nen" in k for k in q.sp.ds)
    q.sua_trang({"viec": "nen", "i": 1, "nen": ""})
    assert not any(cac(q))
    with pytest.raises(viec.Loi):
        q.sua_trang({"viec": "nen", "i": 1, "nen": "sen"})


# ---------- cap nhat app: file cua ban truoc ----------
def ve_ban_1_0(f, hong=False):
    """Bien file save thanh file ban 1.0 ghi. hong: ban 1.0 da mo lai album, bien thanh trang don roi luu de len."""
    d = json.loads(f.read_text(encoding="utf-8"))
    d["phien_ban"] = 5
    for s in d["hien_tai"]["san_pham"].values():
        if hong:
            s["bo_cuc"] = [["BD01-001", b[1][:1], b[2]] for b in s["bo_cuc"]]
    f.write_text(json.dumps(d), encoding="utf-8")
    sua_file(f, ghi_loai_nhu_ban_1_0)
    return f.read_bytes()


def mo_luu(anh, f):
    """Nhu giao dien: mo xong la luu ngay."""
    p = mo(anh, f)
    kq = p.viec["kq"]
    luu(p)
    return p, kq


def test_du_an_ban_truoc_duoc_sao_luu_mot_lan(anh, tmp_path):
    cu = dung(anh, tmp_path, ALBUM)
    f = luu(cu)
    goc = ve_ban_1_0(f)
    p, kq = mo_luu(anh, f)
    ban_sao = list((f.parent / "Previous").rglob("*.tfp"))
    assert [b.read_bytes() for b in ban_sao] == [goc] and ban_sao[0].parent == f.parent / kq["sao_luu"] and not kq["album_lanh"]
    assert xem(p) == xem(cu)
    p, kq = mo_luu(anh, f)
    assert not kq["sao_luu"] and list((f.parent / "Previous").rglob("*.tfp")) == ban_sao
    moc = [m for m in p.so["lich_su"] if m["viec"] in ("Before the app update", "Trước khi cập nhật app")]
    assert len(moc) == 1
    sua_khung(p)
    p.quay_lai(moc[0])
    assert xem(p) == xem(cu)
    q = phien(anh, tmp_path)
    q.mo_du_an({"file": str(ban_sao[0])})
    doi(q)  # mo thang ban sao: du an rieng, du an moi khong bi tao trong Previous
    assert xem(q) == xem(cu) and q.f == ban_sao[0] and q.cd["thu_muc_ra"] == str(tmp_path)


def test_album_ban_1_0_lam_hong_lay_lai_duoc(anh, tmp_path):
    cu = dung(anh, tmp_path, ALBUM)
    f = luu(cu)
    ve_ban_1_0(f, hong=True)
    p, kq = mo_luu(anh, f)
    assert kq["album_lanh"] and xem(p) != xem(cu)
    for i in range(30):  # lam tiep lau, cac ban auto save day nhau ra
        p.so["hien_tai"]["buoc_thu"] = i
        cua_so.tv.them_moc(p.so, "Auto")
    p.quay_lai(kq["album_lanh"])
    assert xem(p) == xem(cu)


def test_khong_sao_luu_duoc_thi_khong_ghi(anh, tmp_path):
    f = luu(dung(anh, tmp_path, ALBUM))
    goc = ve_ban_1_0(f)
    (f.parent / "Previous").write_text("")
    with pytest.raises(viec.Loi):
        cua_so.tv.ghi(f, cua_so.tv.doc(f))
    assert f.read_bytes() == goc


def test_doi_ten_khong_mo_van_sao_luu(anh, tmp_path):
    f = luu(dung(anh, tmp_path, ALBUM))
    goc = ve_ban_1_0(f)
    cua_so.Phien().sua_danh_sach({"file": str(f), "viec": "doi-ten", "ten": "Khac"})
    assert [b.read_bytes() for b in tmp_path.rglob("Previous/*/*.tfp")] == [goc]
