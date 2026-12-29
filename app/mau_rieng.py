"""Mau bo cuc nguoi dung tu tao. Moi mau mot file JSON trong My Layouts, nam canh cac du an, de chep sang may khac cung mot lan
va de cap nhat hay cai lai app khong dung toi. Khong gui di dau.
{phan_mem, phien_ban, tl: rong / cao cua trang, trang: so trang, o: nhu dan_trang.ta_o, luc}"""
import json
import os
import secrets
import traceback
from datetime import datetime

THU_MUC = "My Layouts"
PHIEN_BAN = 1  # file cua ban app moi hon thi bo qua, khong sua, khong xoa
SAI = .03  # moi canh lech khong qua 3% trang thi coi la cung mot mau


def _doc_file(f):
    import hinh
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["phien_ban"] > PHIEN_BAN or not d["o"] or not d["tl"] > 0 or not d["trang"] >= 1:
            return None
        for o in d["o"]:
            if [len([float(v) for v in o[c]]) for c in "hv"] != [4, 4] or not all(-.5 < v < 1.5 for v in o["h"] + o["v"]) or o.get("d", "") not in ("", *hinh.LE):
                return None
            float(o["x"]), float(o["b"])
        return {**d, "luc": str(d.get("luc", "")), "file": f}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def giong(a, b):
    """Hai mau chi khac nhau chut it. Khong xet vien va thu tu cac o."""
    if a["trang"] != b["trang"] or len(a["o"]) != len(b["o"]) or abs(a["tl"] / b["tl"] - 1) > .05:
        return False
    con = list(b["o"])
    for o in a["o"]:
        lech = lambda q: max(abs(x - y) for x, y in zip(o["h"], q["h"])) + (1 if abs(o["x"] - q["x"]) > 2 or o.get("d", "") != q.get("d", "") else 0)
        gan = min(con, key=lech)
        if lech(gan) > SAI:
            return False
        con.remove(gan)
    return True


def tu_khung(k):
    import dan_trang as dt
    qs = [{a: v for a, v in o.items() if a not in "ak"} for o in dt.ta_o(k)]  # an va khoa la viec cua mot trang
    if any("z" in o for o in qs):  # chi nho anh nao de len anh nao; so am de chu cua trang dung mau nay van nam tren
        for z, i in enumerate(int(m[1:]) for m in dt.thu_tu(k) if m[0] == "a"):
            qs[i]["z"] = z - 1000
    return {"tl": round(k["W"] / k["H"], 4), "trang": k["trang"], "o": qs}


def _tat_ca(noi):
    ds = [d for n in noi for f in sorted((n / THU_MUC).glob("*.json")) if (d := _doc_file(f))]
    return sorted(ds, key=lambda d: d["luc"], reverse=True)


def doc(noi):
    """Cac mau trong moi thu muc noi, moi nhat truoc, trung nhau chi giu mot."""
    kq = []
    for d in _tat_ca(noi):
        if not any(giong(d, q) for q in kq):
            kq.append({**d, "id": d["file"].stem})
    return kq


def nho(noi, k, san=()):
    """Ghi khung k vao noi[0], hoac cap nhat mau gan giong da co o do. Gan giong mot khung mau trong san thi thoi. Tra ve ma mau."""
    moi = tu_khung(k)
    if not moi["o"] or any(giong(moi, tu_khung(q)) for q in san):
        return ""
    cu = next((d for d in _tat_ca(noi[:1]) if giong(moi, d)), None)
    day = noi[0] / THU_MUC
    f = cu["file"] if cu else day / f"{len(moi['o'])}-photo_{datetime.now():%Y-%m-%d}_{secrets.token_hex(3)}.json"
    day.mkdir(parents=True, exist_ok=True)
    tam = f.with_suffix(".tam")
    tam.write_text(json.dumps({**{c: v for c, v in (cu or {}).items() if c != "file"}, "phan_mem": "twofold-layout", "phien_ban": PHIEN_BAN, **moi, "luc": datetime.now().isoformat()}, indent=1), encoding="utf-8")
    os.replace(tam, f)
    return f.stem


def tu_nho(noi, trang, ds):
    """Nho cac trang nguoi dung tu sua. Khung mau chi doi hinh dang (phong cach, hinh khung) thi khong phai bo cuc moi. Khong ghi duoc thi bo qua, de viec dang lam (luu, xuat) van xong."""
    import dan_trang as dt
    try:
        for k, _, _ in trang:
            if k["id"] == dt.TU and not k.get("chu"):
                tron, san = dict(tu_khung(k), o=[{**o, "d": ""} for o in dt.ta_o(k)]), dt.cac_mau(k, ds)
                if not any(giong(tron, tu_khung(q)) for q in san):
                    nho(noi, k)
    except OSError:
        traceback.print_exc()


def quen(noi, ma):
    """Xoa mau ma va cac ban gan giong cua no o moi noi."""
    ds = _tat_ca(noi)
    bo = next((d for d in ds if d["file"].stem == ma), None)
    for d in ds:
        if bo and giong(bo, d):
            d["file"].unlink()
