"""tam/*.png (xem xuat.js) -> app/hoa_tiet: moi hoa tiet mot o lap lai duoc.
<ma>.webp, <ma>-2.webp: moi kenh mau la ti le cua mot mau. <ma>-n.webp: sang toi, 128 la khong doi. ds.json: danh sach va bo mau."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
RA = Path(__file__).parent.parent / "app" / "hoa_tiet"
TAM = Path(__file__).parent / "tam"
N, S = 540, 2  # chat lieu: chu ky 540 don vi, 2 px moi don vi (trang bai dang 1080 x 1350 don vi)
P = N * S
rg = np.random.default_rng(5)


def mo(a, r):
    return gaussian_filter(a.astype(np.float32), r, mode="wrap")


def nhieu(r, ngang=None):
    a = gaussian_filter(rg.normal(size=(P, P)).astype(np.float32), (r * S, (r if ngang is None else ngang) * S), mode="wrap")
    return (a - a.mean()) / a.std()


def sang(h, k, s=S):  # anh sang tu goc tren trai
    return np.clip(-(np.roll(h, -1, 0) - np.roll(h, 1, 0) + np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * s * k, -.55, .55)


def luu_bong(ten, s, **k):
    Image.fromarray(np.clip(128 + s * 230, 0, 255).round().astype(np.uint8)).convert("RGB").save(RA / f"{ten}.webp", method=6, **k)


def chat_lieu():
    y, x = np.mgrid[:P, :P] / S
    q = rg.uniform(0, P, (int(N * N / 121), 2))
    lech = [nhieu(6) * 1.5 * S for _ in range(2)]
    d, _ = cKDTree(q, boxsize=P).query(np.stack([(y * S + lech[0]) % P, (x * S + lech[1]) % P], -1).reshape(-1, 2), 2)
    hat = mo(np.clip((d[:, 1] - d[:, 0]).reshape(P, P) / S / 11 * 1.6, 0, 1), S)
    nhan = np.exp(-(nhieu(30) / .05) ** 2) * .6 + np.exp(-(nhieu(14) / .045) ** 2) * .35
    w = 2 * np.pi / 3
    lanh = .055 * nhieu(0, 25) + .055 * nhieu(25, 0) + .03 * np.sin(x * w) * np.sin(y * w)
    k = np.abs((x % 180) - 90)
    return {"da": sang(hat * 1.1, .42) + .045 * nhieu(60) - .05 * (1 - hat),
            "sap": .055 * nhieu(90) + .022 * nhieu(24) + sang(nhieu(2) * .4 + hat * .35 - nhan * 1.6, .16) + .05 * nhan - .02,
            "giay": sang(nhieu(1) * .35 + nhieu(4) * .9, .0525), "lanh": lanh,
            "lua": .10 * (k < 45) - .05 + lanh * .35 - .16 * ((k > 50) & (k < 53))}


DO = {"lanh": 1, "giay": 1.8, "lua": 1, "da-hat": 1, "da-sap": 1, "hoa-da": 1, "damask": .4, "xuongca": .9, "glen": .9, "socphan": .9, "rangcho": .9}
NOI = "may hylua cucday maudonhy cachep gam bachhop song tien hoivan".split()  # net noi nhu theu
if __name__ == "__main__":
    RA.mkdir(exist_ok=True)
    for ten, s in chat_lieu().items():
        luu_bong(f"vai-{ten}", s, quality=82)
    ds = []
    for d in json.loads((TAM / "ds.json").read_text()):
        ma, s, bong, lop = d["ma"], d["S"], None, []
        anh = lambda i: np.asarray(Image.open(TAM / f"{ma}-{i}.png").convert("L")).astype(np.float32) / 255
        if d["loai"] == "mau":
            lop = [anh(i) for i in range(d["n"])]
            if ma in NOI:
                bong = sang(mo(np.minimum(sum(lop), 1), s) * 1.3, .17, s)
        elif d["loai"] == "bong":
            a, goc = anh(0), 128 / 255 if ma == "chan" else .75
            bong = np.where(a > goc, (a - goc) / (1 - goc) / .8, a / goc - 1)
        elif d["T"]:
            t, n = anh(0), anh(1)
            t = np.minimum(t + n, 1)
            dap = mo(t, 2 * s) * 2.2 - mo(n, s) * 2.6
            lop = {"toile": [n * .95 + (t - n).clip(0) * .14], "quat": [n * .9], "vom": [n * .85], "hy": [n * .55]}.get(ma, [])
            bong = {"hoa": lambda: sang(dap, .30, s), "hoa-da": lambda: sang(dap * 1.5, .42, s), "damask": lambda: .10 * mo(t, s) - .08 * n, "hy": lambda: sang(mo(n, s) * 1.6, .2, s)}.get(ma, lambda: None)()
        for j in range(0, len(lop), 3):
            k = [np.round(a * 255).astype(np.uint8) for a in lop[j:j + 3]]
            Image.fromarray(np.dstack(k + [np.zeros_like(k[0])] * (3 - len(k)))).save(RA / f"{ma}{'-2' if j else ''}.webp", lossless=True, method=6, exact=True)
        if bong is not None:
            luu_bong(f"{ma}-n", bong, quality=88)
        ds.append({"ma": ma, "nhom": d["nhom"], "ten": d["ten"], "vi": d["vi"], "o": [d["T"], d["U"]], "bong": bong is not None, "vai": d["vai"],
                   "do": DO.get(ma, .35 if d["vai"] == "lanh" else 1), "bo": d["bo"], "goc": d["goc"], "chinh": d["chinh"]})
    (RA / "ds.json").write_text("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False, separators=(",", ":")) for d in ds) + "\n]\n", encoding="utf-8")
    print(len(ds), sum(p.stat().st_size for p in RA.iterdir()) // 1024, "KB")
