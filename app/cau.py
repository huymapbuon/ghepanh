"""Goi y cau cho trang chu, lay tu kho cau_chu.json. Tu dat san cau hop boi canh, nguoi dung thay luc nao cung duoc."""
import json
import random
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np

import chu

LUC = {"lam-le": ("le", "nhan", "gia-tien", "ruoc-dau"), "cuoi-tiec": ("tiec", "nhay", "sau-tiec", "khach"), "decor": ("chi-tiet",), "backdrop": ("chi-tiet",)}  # tab cua trang: thoi diem hop voi tab do
THOI_DIEM = ("chung", "chuan-bi", "gia-tien", "ruoc-dau", "le", "nhan", "tiec", "nhay", "ngoai-canh", "chi-tiet", "khach")  # dung thu tu cot dau cua models/luc.npy
CHAC, CHAC_TAB, LA = .55, .45, .24  # do tren 12 anh cuoi that va it anh mau: duoi muc nay thi coi nhu khong ro. CHAC_TAB khi tab cua trang cung noi vay. LA: khong giong cau nao
NGUON = ("Ca dao", "Tục ngữ")
BAO = {("bao-in", "ten"): ("bai", "ten.bai"), ("bao-in", "chuong"): ("tit", "chuong.chinh"), ("phong-su", "p18"): ("tit", "ps.tua")}  # trang kieu bao: loai cau trong kho, truong dien. Bai kem ten bao, tit kem dong dan


@lru_cache(1)
def kho():
    return json.loads(Path(__file__).with_name("cau_chu.json").read_text(encoding="utf-8"))


@lru_cache(2)
def _kem(kem):
    return {m[kem] for m in kho() if kem in m}


def _chia(s):
    """Chia ten chuong ra hai dong can nhau nhat."""
    tu = s.split()
    i = min(range(1, len(tu)), key=lambda i: abs(len(" ".join(tu[:i])) - len(" ".join(tu[i:]))))
    return " ".join(tu[:i]), " ".join(tu[i:])


def _dat(c, s, m):
    """Cau s dien vao cac truong nao cua trang chu c. None neu khong hop trang nay."""
    k, l, loai = c["k"], c["l"], m["loai"]
    if (k, l) in BAO:
        can, o = BAO[k, l]
        if loai != can:
            return None
        d, co = {o: s}, {t for t, _, _ in chu.cac_truong(k, l)}
        for t, kem in (("ten.dau", "dau"), ("chuong.phu", "dan")):
            if t in co and kem in m and (t not in c["d"] or c["d"][t] in _kem(kem)):  # ten bao, dong dan nguoi dung da go hay da xoa thi de yen
                d[t] = m[kem]
        return d
    if k == "lop":
        if l == "khung":  # mot dong chu nho tren khung
            return {"lop.chinh": s} if loai == "chu" and len(s) <= 40 else None
        if loai != "chuong":
            return None
        if l in ("tua", "cao"):  # mot dong chu rat lon
            return {"lop.chinh": s} if len(s) <= 9 else None
        return dict(zip(("lop.chinh", "lop.phu"), _chia(s))) if " " in s and len(s) <= 18 else None
    if k in chu.TAI_CHO:
        o = next((t for t, _, _ in chu.cac_truong(k, l) if t in ("ps.tua", "chuong.chinh", "chu.chinh")), None)
        return {o: s} if o and loai == ("chu" if o == "chu.chinh" else "chuong") else None
    if loai != l:
        return None
    d, phu = {f"{l}.chinh": s}, c["d"].get(f"{l}.phu", "").strip()
    if m.get("nguon") and not phu or phu in NGUON:  # ca dao phai ghi nguon; doi sang cau khac thi bo nguon cu
        d[f"{l}.phu"] = m.get("nguon", "")
    return d


def thoi_diem(anh, tab):
    """Cac anh nay chup luc nao trong THOI_DIEM. Khong ro thi "chung"."""
    if not anh:
        return "chung"
    mau = np.load(Path(__file__).with_name("models") / "luc.npy")  # cot dau la so thoi diem, con lai la cau tieng Anh mo ta, tinh san thanh vector nhu tab.npy
    D = np.stack([a["v"] for a in anh]) @ mau[:, 1:].T
    S = 50 * np.array([np.sort(D[:, mau[:, 0] == t], 1)[:, -2:].mean() for t in range(len(THOI_DIEM))])
    p = np.exp(S - S.max())
    t = THOI_DIEM[int(p.argmax())]
    return t if D.max(1).mean() >= LA and 1 / p.sum() >= (CHAC_TAB if t in LUC.get(tab, ()) else CHAC) else "chung"


def goi_y(c, giong, bac, tab, luc="chung", n=60):
    """n cau hop trang chu c, xao tron, cau hop thoi diem luc (khong ro thi theo tab) len truoc: [{cau, chu {truong: chu}, nguon, that}]."""
    uu = LUC.get(tab, ()) if luc == "chung" else (luc,)
    ra = []
    for m in kho():
        if m["giong"] == giong:
            s = m.get("bac", m["c"]) if bac else m["c"]
            d = _dat(c, s, m)
            if d:
                ra.append((random.random() - (.5 if m["luc"] in uu else 0), {"cau": "\n".join(d.values()) if m["loai"] == "tit" else s, "chu": d, "nguon": m.get("nguon", ""), "that": bool(m.get("that"))}))
    return [x for _, x in sorted(ra, key=lambda x: x[0])[:n]]


def tu_dat(c, giong, bac, luc, da_dung, hat=""):
    """Trang chu c voi mot cau dat san. c["tu"] = {truong: chu} nho cau do: con nguyen thi doi loai trang van dat lai duoc, nguoi dung da sua thi thoi.
    Chi lay cau co "tu" trong kho, la cau dung voi dam cuoi nao cung duoc; truong da co chu, hoac nguoi dung da xoa trong, thi khong dien.
    hat: cung hat thi cung cau, de hinh xem thu dung bang trang that."""
    d, tu = dict(c["d"]), c.get("tu", {})
    cu = set()
    if tu and all(d.get(m) == s for m, s in tu.items()):
        cu = {" ".join(s for s in tu.values() if s not in NGUON), *(tu[t] for _, t in BAO.values() if t in tu)}
        d = {m: s for m, s in d.items() if m not in tu}
    ra = []
    for m in kho():
        s = m.get("bac", m["c"]) if bac else m["c"]
        if m.get("tu") and (s in cu or m["giong"] == giong and m["luc"] in (luc, "chung")):
            x = _dat({**c, "d": d}, s, m)
            if x and not any(t in d for t in x):
                ra.append((s not in cu, s in da_dung, m["luc"] != luc, zlib.crc32((hat + s).encode()), s, x))  # cau dang co, roi cau chua dung hop thoi diem, roi cau chung
    moi = {**{t: v for t, v in c.items() if t != "tu"}, "d": d}
    if ra:
        x = min(ra)[-1]
        moi.update(d={**d, **x}, tu=x)
    return moi
