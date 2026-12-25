"""Kho cau goi y app/cau_chu.json: nhan dung, khong trung, font nao cung du chu.   python3 -m pytest tests

Moi dong: c cau, bac ban mien Bac (bo, bat, tat), giong, loai (trang chu, nhu chu.LOAI), luc (thoi diem trong ngay), nguoi (ai noi),
nhan (chu de rieng), nguon (ca dao, tuc ngu: phai ghi kem khi dung), that = 1 thi chi goi y khi dung voi dam cuoi do, khong tu dien,
tu = 1 thi app duoc tu dat vao trang (khong ke chi tiet nao co the sai voi anh)."""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("GHEPANH_HOME", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import numpy as np

import cau
import chu

CAU = json.loads((Path(chu.__file__).parent / "cau_chu.json").read_text(encoding="utf-8"))
LUC = {"chung", "chuan-bi", "an-hoi", "gia-tien", "ruoc-dau", "le", "nhan", "tiec", "nhay", "sau-tiec", "ngoai-canh", "chi-tiet", "khach", "ky-niem"}


def test_nhan():
    assert len(CAU) >= 3000
    for m in CAU:
        assert m["giong"] in ("trang-trong", "di-dom") and m["loai"] in chu.LOAI and m["loai"] != "ten" and m["luc"] in LUC, m
        assert (m["nguoi"] == "dan-gian") == ("nguon" in m), m


def test_khong_trung():
    ds = [m["c"].lower() for m in CAU]
    assert len(ds) == len(set(ds))


def test_font_du_chu():
    ky_tu = {k for m in CAU for s in (m["c"], m.get("bac", "")) for k in s + s.upper()} - set(" \n")
    for f in sorted(chu.DAY.glob("*.ttf")):
        trong = chu._font(f.stem, 40).getmask("\uffff").getbbox(), bytes(chu._font(f.stem, 40).getmask("\uffff"))
        thieu = [k for k in ky_tu if (chu._font(f.stem, 40).getmask(k).getbbox(), bytes(chu._font(f.stem, 40).getmask(k))) == trong]
        assert not thieu, (f.stem, thieu)


def test_vua_trang():
    """Cau dai nhat cua moi loai trang van vua o chu cua moi phong cach."""
    for loai in ("loi", "chuong", "chu"):
        ds = sorted((m["c"] for m in CAU if m["loai"] == loai), key=len)[-15:]
        for ten, (_, _, trang, _) in chu.KIEU.items():
            h = next((h for h in trang.get(loai, ()) if h.get("truong") == "chinh"), None)
            if not h:
                continue
            rong, cao = h["w"] / 100 * chu.MAU, h["h"] / 100 * chu.MAU * 1.25
            for s in ds:
                co, dong, tren, duoi = chu._dan(h["font"], s.upper() if h["hoa"] else s, rong, cao, h["co"] / 100 * chu.MAU, h["lh"], h["gian"], h["cot"])
                assert duoi - tren <= cao and co >= 1.8 / 100 * chu.MAU, (ten, loai, s, co)


def test_goi_y_moi_trang():
    """Trang chu nao (tru trang chi co ten va ngay) cung co it nhat 5 cau moi giong, va chi dien vao truong co that cua trang do."""
    for k in (k for k in chu.KIEU if k not in ("vo", "luoi")):
        for l in chu.cac_loai(k):
            truong = {m for m, _, _ in chu.cac_truong(k, l)}
            for giong in ("trang-trong", "di-dom"):
                ds = cau.goi_y({"k": k, "l": l, "d": {}}, giong, True, "cuoi-tiec")
                assert (len(ds) >= 5) == any(not m.startswith("ten.") for m in truong), (k, l, giong, len(ds))
                assert all(set(x["chu"]) <= truong for x in ds), (k, l)


def test_ca_dao_ghi_nguon():
    lay = lambda d: cau.goi_y({"k": "thoi-trang", "l": "loi", "d": d}, "trang-trong", False, "", n=9999)
    assert all(x["chu"].get("loi.phu") == x["nguon"] for x in lay({}) if x["nguon"])
    assert all(x["chu"]["loi.phu"] == x["nguon"] for x in lay({"loi.phu": "Ca dao"}))  # doi sang cau khac thi bo nguon cu
    assert not any("loi.phu" in x["chu"] for x in lay({"loi.phu": "Mẹ"}))  # nguoi dung da go thi khong ghi de


def test_tu_dat():
    """Moi loai trang deu dat san duoc mot cau an toan, dung thoi diem, khong lap, va khong dong toi chu nguoi dung da go hay da xoa."""
    for k in (k for k in chu.KIEU if k not in ("vo", "luoi")):
        for l in chu.cac_loai(k):
            for giong in ("trang-trong", "di-dom"):
                c = cau.tu_dat({"k": k, "l": l, "d": {}}, giong, False, "le", set())
                if giong == "trang-trong" or k != "lop":
                    assert bool(c["d"]) == any(not m.startswith("ten.") for m, _, _ in chu.cac_truong(k, l)), (k, l, giong)
                assert c["d"] == c.get("tu", {})
    dat = lambda c, luc="le", dung=(): cau.tu_dat(c, "trang-trong", False, luc, set(dung))
    m = {m["c"]: m for m in CAU}
    t = {"k": "thoi-trang", "l": "chu", "d": {}}
    a = dat(t)
    s = a["d"]["chu.chinh"]
    assert m[s]["luc"] == "le" and m[s]["tu"] and "that" not in m[s]
    assert dat(t, dung=[s])["d"]["chu.chinh"] != s
    assert dat({**a, "k": "phong-su", "l": "p1"})["d"].keys() == {"ps.tua"}  # chua sua thi doi loai trang la dat lai, khong de lai cau cu
    assert dat(a, "tiec")["d"] == a["d"]  # van hop thi giu nguyen cau dang co
    for go in ("Chữ tôi gõ", ""):
        b = dat({**a, "d": {"chu.chinh": go}})
        assert b["d"] == {"chu.chinh": go} and "tu" not in b


def test_thoi_diem():
    """Anh giong han mot cau mo ta thi ra dung thoi diem do; khong giong cau nao, hoac khong co anh, thi la "chung"."""
    mau = np.load(Path(cau.__file__).with_name("models") / "luc.npy")
    assert set(mau[:, 0]) == set(range(len(cau.THOI_DIEM))) and set(cau.THOI_DIEM) <= LUC
    for t, ten in enumerate(cau.THOI_DIEM):
        v = mau[mau[:, 0] == t, 1:].mean(0)
        assert cau.thoi_diem([{"v": v / np.linalg.norm(v)}], "") == ten
    assert cau.thoi_diem([], "lam-le") == "chung"
    assert cau.thoi_diem([{"v": -v}], "lam-le") == "chung"
