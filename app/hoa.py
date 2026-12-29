"""Hoa tiet nen trang. Mau nen luu trong cai dat "nen": "#rrggbb" la mau tron, "<ma> #nen #mau1 #mau2..." la hoa tiet.
Hinh nam trong hoa_tiet/, do ve_hoa_tiet/ o thu muc goc tao ra."""
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor

THU_MUC = Path(__file__).parent / "hoa_tiet"
DS = {d["ma"]: d for d in json.loads((THU_MUC / "ds.json").read_text(encoding="utf-8"))}


def hop_le(nen):
    ma, *mau = str(nen).split(" ")
    mau = mau if ma in DS else [ma, *mau]
    return all(re.fullmatch(r"#[0-9a-fA-F]{6}", m) for m in mau) and len(mau) == (len(DS[ma]["bo"][0]) if ma in DS else 1)


def _mo(ten):
    with Image.open(THU_MUC / f"{ten}.webp") as im:
        return np.asarray(im.convert("RGB"))


def _doi_co(a, co):
    """Thu phong mot o lap lai: them mep tu phia doi dien de cho noi khong lo."""
    m = 8
    h, w = a.shape[:2]
    return Image.fromarray(np.pad(a, ((m, m), (m, m), (0, 0)), "wrap")).resize(co, Image.Resampling.LANCZOS, box=(m, m, m + w, m + h))


def _lat(o, W, H):
    to = Image.new(o.mode, (W, H))
    for y in range(0, H, o.height):
        for x in range(0, W, o.width):
            to.paste(o, (x, y))
    return to


def _bong(to, a, co, do=1):
    """Lam sang hoac toi theo a, 128 la giu nguyen."""
    s = _lat(_doi_co(a, co).getchannel(0), *to.size)
    to.paste((255, 255, 255), (0, 0), s.point([min(255, max(0, round((v - 128) / 230 * do * 204))) for v in range(256)]))
    to.paste((0, 0, 0), (0, 0), s.point([min(255, max(0, round((128 - v) / 230 * do * 255))) for v in range(256)]))


@lru_cache(2)
def _nen(nen, W, H, k):
    ma, *mau = nen.split(" ")
    if ma not in DS:
        return Image.new("RGB", (W, H), ma)
    d = DS[ma]
    mau = [np.array(ImageColor.getrgb(m), np.float32) for m in mau]
    co = tuple(max(1, round(v * k)) for v in d["o"])
    if len(mau) > 1:
        lop = [_doi_co(_mo(ma + duoi), co) for duoi in ("", "-2")[:(len(mau) + 1) // 3]]
        o = Image.new("RGB", co)
        for y in range(0, co[1], 256):  # tung dai, de trang in lon khong ton nhieu bo nho
            t = np.concatenate([np.asarray(im.crop((0, y, co[0], min(co[1], y + 256)))) for im in lop], 2)[..., :len(mau) - 1].astype(np.float32) / 255
            o.paste(Image.fromarray((mau[0] + t @ np.stack([m - mau[0] for m in mau[1:]])).clip(0, 255).round().astype(np.uint8)), (0, y))
        to = _lat(o, W, H)
    else:
        to = Image.new("RGB", (W, H), nen.split(" ")[1])
    if d["bong"]:
        _bong(to, _mo(f"{ma}-n"), co)
    if d["vai"]:
        _bong(to, _mo(f"vai-{d['vai']}"), (max(1, round(540 * k)),) * 2, d["do"])
    return to


def nen_trang(nen, W, H, trang=1):
    """Nen W x H px. trang: so trang nam canh nhau. Hoa van to nho theo dien tich mot trang, trang bai dang 1080 x 1350 la co goc."""
    return _nen(nen, W, H, (W / trang * H / 1458000) ** .5).copy()


def hinh_nho(nen):
    """O xem thu trong bang chon."""
    return _nen(nen, 200, 240, .3)
