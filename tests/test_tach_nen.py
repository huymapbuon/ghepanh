"""Nut Tach nen va trang chong lop, voi mat na gia thay cho Apple Vision.   python3 -m pytest tests"""
import hashlib

import cv2
import numpy as np
import pytest
from PIL import Image

import test_mo_lai as nen  # dat GHEPANH_HOME va duong dan app
import chu
import dan_trang as dt
import lop
import tach
import viec


def nguoi_gia(w=600, h=900, x=300, dau=250, ban=90):
    """Anh mot nguoi mau do tren nen xanh, va mat na dung cua no."""
    m = np.zeros((h, w), np.uint8)
    cv2.circle(m, (x, dau + ban), ban, 255, -1, cv2.LINE_AA)
    cv2.rectangle(m, (x - 150, dau + 2 * ban), (x + 150, h), 255, -1)
    im = np.empty((h, w, 3), np.uint8)
    im[:] = (40, 90, 200)
    return Image.fromarray(np.where(m[..., None] > 127, np.uint8([210, 60, 40]), im)), m


@pytest.fixture(scope="module")
def anh(tmp_path_factory):
    d = tmp_path_factory.mktemp("anh")
    for i in range(6):
        nguoi_gia(x=300 + 5 * i)[0].save(d / f"nguoi{i}.png")
    Image.effect_noise((600, 400), 60).convert("RGB").save(d / "trong.png")
    return d


@pytest.fixture(autouse=True)
def vision(monkeypatch):
    """Mat na = cho mau do. Anh khong co mau do thi khong tach duoc."""
    def gia(im):
        p = np.asarray(im).astype(int)
        m = ((p[..., 0] > 150) & (p[..., 2] < 100)).astype(np.uint8) * 255
        return m if m.any() else None
    tach._nho.clear()
    monkeypatch.setattr(tach, "_vision", gia)
    monkeypatch.setattr(tach, "co_vision", lambda: True)


@pytest.fixture
def p(anh, tmp_path):
    return nen.dung(anh, tmp_path, nen.BAI)


def cho(p, ten):
    return next((t, s) for t, (_, n, _) in enumerate(p.sp.trang) for s, a in enumerate(n) if a["ten"] == ten)


def bat(p, ten="nguoi0.png"):
    p.bat_tach({"tu": cho(p, ten), "bat": True})
    return cho(p, ten)


def vao(p, loai, ten="nguoi0.png"):
    t, s = cho(p, ten)
    p.sua_trang({"viec": "lop", "i": t, "s": s, "loai": loai})
    return cho(p, ten)


def test_mep_toc_dung_hinh():
    im, m = nguoi_gia()
    tho = cv2.erode(m, np.ones((7, 7)))  # mat na hut 3 px: phai lay lai dung mep that
    a = np.asarray(tach.Tach(im, tho).mat).astype(int)
    assert np.abs(a - m)[100:].mean() < .4 * np.abs(tho.astype(int) - m)[100:].mean()


def test_mac_dinh_tat(p):
    assert not p.sp.tach and not any(o["tach"] for t in p.bo_cuc({})["trang"] for o in t["o"])
    t, s = cho(p, "nguoi0.png")
    with pytest.raises(viec.Loi):
        p.sua_trang({"viec": "lop", "i": t, "s": s, "loai": "tua"})
    vao(p, "anh")  # mau quanh anh khong can tach


def test_khong_thay_nguoi(p):
    with pytest.raises(viec.Loi):
        bat(p, "trong.png")
    assert not p.sp.tach


@pytest.mark.parametrize("loai", [m for m in chu.LOAI_LOP if m != "anh"])
def test_dinh_dau_dung_cho(p, loai):
    bat(p)
    i, _ = vao(p, loai)
    k, nhom, _ = p.sp.trang[i]
    im = np.asarray(dt.ve(k, nhom, "#ffffff", p.sp.cat)).astype(int)
    do = np.abs(im - [210, 60, 40]).sum(2) < 12  # chi mau ao cua nguoi, khac mau chu
    dau = np.where(do.sum(1) > 20)[0].min() / k["H"]
    assert abs(dau - chu.lop(k)["dau"]) < .02
    assert do[-1].any()  # chan nguoi cham day trang


def test_chu_nam_sau_nguoi(p):
    bat(p)
    i, _ = vao(p, "cao")
    k, nhom, _ = p.sp.trang[i]
    truoc = np.asarray(dt.ve(k, nhom, "#ffffff", p.sp.cat)).astype(int)
    p.sua_trang({"viec": "chu", "i": i, "chu": {"lop.chinh": "MINH"}})
    k, nhom, _ = p.sp.trang[i]
    khac = np.abs(np.asarray(dt.ve(k, nhom, "#ffffff", p.sp.cat)).astype(int) - truoc).sum(2) > 30
    nguoi = np.abs(truoc - [210, 60, 40]).sum(2) < 12
    assert khac.sum() > 5000 and (khac & nguoi).sum() < .001 * nguoi.sum()  # tru vai diem o mep


def test_nen_den_trang_nguoi_giu_mau(p):
    t, s = bat(p)
    p.den({"tu": [t, s], "kieu": "nen", "ca_trang": False})
    k, nhom, _ = p.sp.trang[t]
    im = np.asarray(dt._nap_o((nhom[s], k["o"][s], None, "nen", 1))).astype(int)
    lech = im.max(2) - im.min(2)
    assert (lech > 120).any() and (lech < 3).any() and ((im[..., 2] - im[..., 0]) > 20).mean() < .001  # con do, het xanh


def test_tat_thi_tra_lai(p):
    t, s = bat(p)
    p.den({"tu": [t, s], "kieu": "nen", "ca_trang": False})
    i, _ = vao(p, "suot")
    p.sua_trang({"viec": "chu", "i": i, "chu": {"lop.chinh": "An"}})
    p.bat_tach({"tu": [i, 0], "bat": False})
    k = p.sp.trang[i][0]
    assert k["chu"]["l"] == "anh" and k["chu"]["d"]["lop.chinh"] == "An"
    assert not p.sp.tach and not p.sp.den and not p.sp.cat


@pytest.mark.parametrize("nhan", [nen.BAI, nen.CAROUSEL, nen.ALBUM])
def test_luu_mo_lai_va_xuat(anh, tmp_path, nhan):
    goc = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in anh.iterdir()}
    p = nen.dung(anh, tmp_path, nhan)
    bat(p)
    i, _ = vao(p, "rong")
    p.sua_trang({"viec": "chu", "i": i, "chu": {"lop.chinh": "Hạ", "lop.phu": "Vy"}})
    q = nen.mo(anh, nen.luu(p))
    a, b = (dt.ve(dt.thu_nho(x.sp.trang[i][0], 900), x.sp.trang[i][1], "#ffffff", x.sp.cat, x.sp.den) for x in (p, q))
    assert q.sp.tach == {"nguoi0.png"} and np.abs(np.asarray(a).astype(int) - np.asarray(b)).max() <= 3
    q.xuat({"san_pham": [q.sp.ten], "kem_anh": False})
    nen.doi(q)
    assert {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in anh.iterdir()} == goc


def test_may_khong_co_vision(p, monkeypatch):
    """Du an lam tren may khac: van mo va ve duoc, co nhac."""
    bat(p)
    i, _ = vao(p, "net")
    tach._nho.clear()
    monkeypatch.setattr(tach, "_vision", lambda im: None)
    k, nhom, _ = p.sp.trang[i]
    dt.ve(k, nhom, "#ffffff", p.sp.cat)
    assert any(j == 0 for j, _ in dt.canh_bao(k, nhom, "bai-dang", p.sp.cat))
