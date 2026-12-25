"""Bia album: tam mau ve duoc o moi kho, luu va mo lai, hoan tac, xuat du file, chu khong tran.   python3 -m pytest tests"""
import json
import re
import zlib

import pytest
from PIL import Image
from test_mo_lai import ALBUM, BAI, anh, doi, dung, luu, mo  # noqa: F401

import chu
import dan_trang as dt
import thu_vien as tv
import vo

FILE = {"b1": {"text.pdf", "text.png"}, "b2": {"text.pdf", "text.png", "photo.jpg"}, "b3": {"text.pdf", "text.png"}, "b4": {"text.pdf", "text.png", "photo.jpg"},
        "b5": {"photo.jpg"}, "b6": {"label.jpg"}, "b7": {"wrap.jpg"}, "b8": {"text.pdf", "text.png"}}


@pytest.mark.parametrize("k", vo.VO)
@pytest.mark.parametrize("kho", [(25, 35), (30, 20), (30, 30), (20, 20)])
def test_chu_vua_bia(k, kho):
    for ten in ("An & Vy", "Nguyễn Hoàng Phương & Trần Ngọc Minh Khuê"):
        for f in chu.cac_font("vo", k):
            w, h = kho[0] * 30, kho[1] * 30
            m = vo.mat_na(vo._trang(vo.sach({"k": k, "ten": ten, "ngay": "12.12.2026", "f": f}), w, h)).getbbox()
            assert m[0] >= vo.GAY * w and m[1] > 0 and m[2] < w and m[3] < h, (ten, f, m)


def test_sach():
    v = vo.sach({"k": "b99", "mau": "red", "kim": "bac", "f": "La", "gay": "", "gap": 999, "la": 1})
    assert v == {**vo.MAC_DINH, "kim": "bac", "gap": 40}
    assert vo.sach({"k": "b5", "mau": "#112233", "kim": "vang"})["mau"] == ""


def test_pdf_net_chu():
    """Net trong file vector trung voi hinh chu, dung kho, dung mau 100% K."""
    v = vo.sach({"k": "b3", "ten": "Đức & Nguyệt", "ngay": "12.12.2026"})
    p = vo.pdf_chu(v, 200, 200)
    assert b"MediaBox[0 0 566.929 566.929]" in p
    noi = zlib.decompress(re.search(rb"stream\n(.*)\nendstream", p, re.S)[1]).decode()
    assert noi.startswith("0 0 0 1 k") and noi.endswith("f*")
    so = [(float(a), float(b)) for a, b in re.findall(r"([\d.]+) ([\d.]+) [ml]", noi)]
    m = vo.mat_na(vo._trang(v, 2000, 2000)).getbbox()
    pdf = min(x for x, _ in so), 566.929 - max(y for _, y in so), max(x for x, _ in so), 566.929 - min(y for _, y in so)
    assert all(abs(a / 566.929 * 2000 - b) < 5 for a, b in zip(pdf, m)), (pdf, m)


def test_luu_hoan_tac_xuat(anh, tmp_path):
    p = dung(anh, tmp_path, BAI, ALBUM)
    h = p.bia_album({})
    assert not h["co"] and h["v"]["ten"] == "Thu" and h["v"]["ngay"] == "24.12.2026"
    d = {"nhan": dict(p.sp.nhan), "chon": range(18), "cu": False, "buoc": 3}
    p.ghi_buoc(d)
    p.bia_album({"v": {**h["v"], "k": "b2", "anh": 4}})
    p.ghi_buoc(d)
    assert p.bo_cuc({})["vo"]
    p.hoan_tac({"toi": False})
    assert p.sp.vo is None
    p.hoan_tac({"toi": True})
    assert p.sp.vo["anh"] == p.kq["anh"][4]["ten"]
    q = mo(anh, luu(p))
    assert q.sp.vo == p.sp.vo and q.bia_album({})["v"]["anh"] == 4
    for k, co in FILE.items():
        q.bia_album({"v": {**h["v"], "k": k}})
        assert q.hinh_vo(300, json.dumps({**h["v"], "k": k}))[:2] == b"\xff\xd8"
        q.xuat({"san_pham": [q.sp.ten], "kem_anh": False})
        doi(q)
        thu = q.f.parent / tv.XUAT / tv.ten_file(q.sp.ten) / "cover"
        assert {x.name for x in thu.iterdir()} == {"cover.txt", "cover_preview.jpg", *("cover_" + x for x in co)}, k
    with Image.open(thu / "cover_text.png") as im:
        assert im.size == (dt.mm(250), dt.mm(350)) and im.mode == "RGBA"
    q.bia_album({"v": None})
    q.xuat({"san_pham": [q.sp.ten], "kem_anh": False})
    doi(q)
    assert not thu.exists()


def test_tam_boc(anh, tmp_path):
    """Tam bia boc tron dung kich thuoc: hai mat, gay, mep gap."""
    p = dung(anh, tmp_path, ALBUM)
    v = vo.sach({"k": "b7", "ten": "Thu"})
    for a in p.kq["anh"][:4]:
        assert vo.trai_phang(v, 500, 700, 40, 30, a)[0].size == (2 * 500 + 40 + 60, 760)


def test_xuat_hai_lan_cung_giay(tmp_path):
    import os

    import thu_vien as tv
    (tmp_path / tv.XUAT).mkdir()
    for i in range(4):
        tam = tmp_path / "tam"
        tam.mkdir()
        (tam / f"{i}.jpg").write_bytes(b"x")
        os.utime(tv.thay_ban_xuat(tmp_path, "Album", tam), (1, 1))  # moi ban xuat deu cung mot gio
    assert sorted(f.name for f in (tmp_path / tv.CU).rglob("*.jpg")) == ["0.jpg", "1.jpg", "2.jpg"]
