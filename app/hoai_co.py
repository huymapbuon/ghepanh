"""Trang hoai co lam san: khung giay anh cu, phim va nen da. Dat xong thi la trang tu sua binh thuong, khung nao cung doi duoc."""
import hinh

# (x0, y0, x1, y1 theo ti le trang, hinh dang, goc xoay, kieu den trang)
_R = lambda *h, x=0, d="rang", den="am": (*h, d, x, den)
_dai = lambda y0, y1, n, **k: [_R(i / n, y0, (i + 1) / n, y1, d="phim", **k) for i in range(n)]
MAU = {
    "n6a": (("Three deckle prints", "Ba ảnh mép răng"), "da-sap #5b2a22", [_R(.06, .05, .60, .47, x=2), _R(.52, .34, .94, .72, x=-3), _R(.08, .62, .66, .95, x=1.5)]),
    "n6b": (("Film frame and prints", "Khung phim và ba ảnh"), "da-hat #d8c8b2", [_R(.04, .06, .96, .36, d="phim"), _R(.07, .41, .50, .93, x=2), _R(.54, .40, .93, .65, x=-2), _R(.55, .68, .95, .96, x=1.5)]),
    "n6c": (("Stamp, torn and deckle", "Tem, giấy xé, mép răng"), "da-sap #b89a78", [_R(.07, .06, .52, .48, d="tem", x=-2), _R(.50, .10, .94, .52, d="xe", x=3, den=""), _R(.08, .54, .45, .80, x=2), _R(.50, .57, .93, .93, x=-1.5)]),
    "n6d": (("Photo corners and 120 film", "Cài góc và phim 120"), "giay #2a2b2e", [_R(.06, .05, .53, .50, d="goc"), _R(.57, .05, .94, .26, d="goc"), _R(.57, .29, .94, .50, d="goc"), _R(.06, .54, .52, .95, d="phim120"), _R(.56, .54, .94, .95, d="phim120")]),
    "n6e": (("Film running down", "Dải phim chạy dọc"), "da-hat #6d3f2a", [*(_R(.05, i / 3, .33, (i + 1) / 3, d="phimd", den="") for i in range(3)), _R(.40, .07, .93, .58, d="goc"), _R(.45, .63, .90, .93, d="goc")]),
    "n6f": (("Film running across", "Dải phim chạy ngang"), "da-hat #24402f", [*_dai(.06, .265, 3, den="mem"), _R(.07, .31, .52, .75, x=1.5), _R(.56, .33, .94, .64, x=-2), _R(.40, .69, .93, .96, x=1)]),
    "n23": (("Contact sheet", "Bản rọi thử"), "#e9e6de", [(*o[:4], "phimdo" if (j, i) == (1, 1) else "phim", 0, "mem") for j in range(4) for i, o in enumerate(_dai(j / 4, (j + 1) / 4, 3))]),
}


def cac_o(k, ma):
    """Hinh dang cac o (nhu dan_trang.ta_o) va kieu den trang cua chung cho trang co khung k. Trang doi: trang ben phai la hinh doi xung cua trang ben trai."""
    W, H, n = k["W"], k["H"], k["trang"]
    (bl, tren, duoi, _), w = k["vung"], (k["W"] - 2 * k["vung"][0]) / n
    y = lambda v: v if v in (0, 1) else round((bl + tren + v * (H - 2 * bl - tren - duoi)) / H, 5)
    qs, den = [], []
    for i in range(n):
        x = lambda v: i / n if v == 0 and i else (i + 1) / n if v == 1 and i < n - 1 else v if v in (0, 1) else round((bl + (i + v) * w) / W, 5)
        for x0, y0, x1, y1, d, xoay, kieu in MAU[ma][2]:
            if i % 2:
                x0, x1, xoay = 1 - x1, 1 - x0, -xoay
            qs.append({"h": [x(x0), y(y0), x(x1), y(y1)], "v": [0] * 4, "x": xoay, "b": int(d in hinh.CO_BONG), "d": d})
            den.append(kieu)
    return qs, den
