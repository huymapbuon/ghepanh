"""Grid Instagram: bon kieu, khong lap anh, luu va mo lai, xuat dung thu tu.   python3 -m pytest tests"""
import json

from PIL import Image
from test_mo_lai import BAI, anh, doi, dung, luu, mo  # noqa: F401

import luoi
import thu_vien as tv

IG = dict(BAI, nen_tang="instagram", kho="")


def test_sach():
    v = luoi.sach({"k": "la", "o": [1] * 20, "chu": [5], "mau": ["red"], "f": "La"})
    assert v == {"k": "g1", "o": [1, 1, 1, 1, None, None, 1, 1, 1], "chu": ["5", "", ""], "mau": [], "f": ""}
    assert luoi.sach({"k": "g3", "mau": ["#112233"]})["mau"] == luoi.MAU["g3"]


def test_bon_kieu(anh, tmp_path):
    p = dung(anh, tmp_path, IG)
    assert not p.grid({})["co"]
    for a in p.kq["anh"]:  # anh thu mot mau deu nen app tuong la den trang
        a["den_trang"] = False
    for k in luoi.KIEU:
        g = p.grid({"v": {"k": k}})
        o = [i for i in g["v"]["o"] if i is not None]
        assert len(o) == len(luoi.o_anh(k)) == len(set(o)), k
        assert p.hinh_grid(90, json.dumps(g["v"]))[:2] == b"\xff\xd8"
    theo = {a["ten"]: a for a in p.kq["anh"]}
    v = p.day_luoi(p.sp, luoi.sach({"k": "g1"}))
    a = theo[v["o"][3]]
    assert a["tl"] > 1  # hang giua la anh ngang
    bai = luoi.ve(v, theo, {}, 200)
    assert len(bai) == 9 and {im.size for im in bai} == {(200, 267)}
    b = luoi.ve(p.day_luoi(p.sp, luoi.sach({"k": "g2"})), theo, {}, 60)
    mau = [max(max(c) - min(c) for _, c in im.resize((8, 8)).getcolors()) for im in b]
    assert max(mau[1::2]) <= 2 < min(mau[::2])  # o le den trang, o chan co mau


def test_luu_xuat(anh, tmp_path):
    p = dung(anh, tmp_path, IG)
    g = p.grid({"v": {"k": "g4", "mau": ["#102030"]}})
    o = g["v"]["o"]
    o[0], o[8] = o[8], o[0]
    assert p.grid({"v": g["v"]})["v"]["o"] == o  # doi cho thi cac o khac dung yen
    q = mo(anh, luu(p))
    assert q.sp.luoi == p.sp.luoi and q.bo_cuc({})["luoi"]
    q.xuat({"san_pham": [q.sp.ten], "kem_anh": False})
    doi(q)
    thu = q.f.parent / tv.XUAT / tv.ten_file(q.sp.ten) / "grid"
    assert {x.name for x in thu.iterdir()} == {*(f"grid_{i}.jpg" for i in range(1, 10)), "grid_preview.jpg", "grid.txt"}
    with Image.open(thu / "grid_1.jpg") as im, Image.open(thu / "grid_preview.jpg") as xem:
        assert im.size == (1080, 1440)
        goc = im.resize((36, 48)).getpixel((18, 24)), xem.crop((xem.width - 360, xem.height - 480, xem.width, xem.height)).resize((36, 48)).getpixel((18, 24))
        assert all(abs(a - b) < 30 for a, b in zip(*goc))  # bai dang dau tien la o duoi cung ben phai


def test_it_anh(anh, tmp_path):
    """It anh hon so o thi dung lai, khong loi."""
    p = dung(anh, tmp_path, IG)
    p.sp.dung = p.sp.dung[:3]
    assert all(i is not None for i in p.grid({"v": {"k": "g2"}})["v"]["o"])
