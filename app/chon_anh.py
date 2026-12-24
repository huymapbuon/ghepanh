"""Cham diem va xep hang anh tiec tu 0 den 5 sao, rieng tung tab."""
import math
import statistics
from collections import Counter
from datetime import datetime

from viec import L

NGHI = 8 * 60       # nghi chup lau hon 8 phut thi tinh la sang phan khac cua buoi tiec
MUC = (1, .65, .35, .15, .05)  # tu 1 sao, 2 sao... tro len chiem bay nhieu trong so anh khong loi cua tab: hinh thap, cang nhieu sao cang it
SAN = (0, 0, 3, 2, 1)          # nhung khong it hon bay nhieu tam, de tab it anh van du mot bo cuc
NHOE = .25                     # net chua bang 1/4 muc giua cua ca buoi thi la mo that. Anh net binh thuong o 80 anh tiec toi deu tu 0.4
DU_NET = .6                    # net tu 60% muc giua cua ca buoi la du, net hon nua gan nhu khong duoc cong them
DOAN_DAI = 25 * 60  # phan dai hon 25 phut thi chia nho tiep


def _hang(ds, lay):
    """Xep hang 0-1 trong nhom."""
    ds = sorted(ds, key=lay)
    return {a["ten"]: i / max(1, len(ds) - 1) for i, a in enumerate(ds)}


def _net_mat(a):
    return max((m["net"] for m in a["mat"][:3] if m["net"] is not None), default=None)


def ti_le_nham(a):
    mo = [m["mo"] for m in a["mat"] if m["mo"] is not None]
    # 0.25: nguoi A cuoi hip mat hay bi do 0.3-0.5, de nguong 0.5 thi bao oan gan nua so anh tiec that
    return sum(v < 0.25 for v in mo) / len(mo) if mo else 0


def cham_diem(anh):
    """Anh co mat: do net tren khuon mat. Anh khong mat (trang tri, khong gian): do net vung ro nhat."""
    co = [a for a in anh if _net_mat(a) is not None]
    khong = [a for a in anh if _net_mat(a) is None]
    net = {**_hang(co, _net_mat), **_hang(khong, lambda a: a["net"])}
    dep = _hang([a for a in anh if a["dep"] is not None], lambda a: a["dep"])
    if dep or any(a["ai"] for a in anh):  # may khong cham duoc tham my thi do net van phai lam viec xep hang
        for nhom, lay in ((co, _net_mat), (khong, lambda a: a["net"])):
            giua = statistics.median(map(lay, nhom)) if nhom else 0
            for a in nhom:
                du = min(1, max(0, (lay(a) / giua - NHOE) / (DU_NET - NHOE))) if giua else 1
                net[a["ten"]] = .95 * du + .05 * net[a["ten"]]
    for a in anh:
        phan = [(net[a["ten"]], 0.4), (a["cl_mat"] if a["cl_mat"] is not None else (0.6 if a["mat"] else 0.4), 0.25)]
        if a["ai"]:
            phan.append((a["ai"]["diem"] / 10, 0.35))
        elif a["ten"] in dep:
            phan.append((dep[a["ten"]], 0.35))
        a["nham"] = ti_le_nham(a)
        nhom, lay = (co, _net_mat) if _net_mat(a) is not None else (khong, lambda a: a["net"])
        a["nhoe"] = len(nhom) >= 5 and lay(a) < NHOE * statistics.median(map(lay, nhom))
        # hon nhau, cuoi lon cung nham mat, nen chi tru nhe
        a["diem"] = sum(d * t for d, t in phan) / sum(t for _, t in phan) - 0.25 * a["nham"] - (0.4 if a["ai"] and a["ai"]["loi"] else 0)


def gom_chum(anh):
    """Anh bam lien tuc cung mot canh vao chung mot chum."""
    chum = []
    for a in anh:
        if chum:
            b = chum[-1][-1]
            khac = sum(x != y for x, y in zip(a["bam"], b["bam"]))
            sat = a["gio"] and b["gio"] and a["gio"] - b["gio"] <= 5
            if a["doan"] == b["doan"] and abs(a["tl"] - b["tl"]) < 0.05 and khac <= (12 if sat else 5):
                chum[-1].append(a)
                continue
        chum.append([a])
    return chum


def dai_dien(chum):
    """Trong mot chum thi nham mat bi tru nang, vi thuong co tam khac mo mat."""
    return max(chum, key=lambda a: (not a["nhoe"], a["diem"] - 0.4 * a["nham"]))


def chia_doan(anh):
    """Danh so phan cua buoi tiec vao a['doan']. Tra ve True neu chia duoc theo gio chup."""
    if not all(a["gio"] for a in anh):
        moi = max(1, math.ceil(len(anh) / 40))
        for i, a in enumerate(anh):
            a["doan"] = i * moi // len(anh)
        return False
    dai, truoc = [], None
    for a in anh:
        if truoc is None or a["gio"] - truoc > NGHI:
            dai.append([])
        dai[-1].append(a)
        truoc = a["gio"]
    so = 0
    for d in dai:
        dau, tong = d[0]["gio"], d[-1]["gio"] - d[0]["gio"]
        k = max(1, math.ceil(tong / DOAN_DAI))
        for a in d:
            a["doan"] = so + min(k - 1, int((a["gio"] - dau) / (tong + 1) * k))
        so += k
    return True


def _thu_tu(anh):
    """Xep anh cua mot tab: phan nao cua buoi tiec cung co mat som, khoanh khac moi dung truoc, roi toi diem cao."""
    doan = {}
    for a in sorted(anh, key=lambda a: -a["diem"]):
        doan.setdefault(a["doan"], []).append(a)
    for k, v in doan.items():
        lan, hang = Counter(), []
        for a in v:  # tam thu may cua cung mot canh
            hang.append((lan[a["canh"]], -a["diem"], a))
            lan[a["canh"]] += 1
        doan[k] = [a for _, _, a in sorted(hang, key=lambda h: h[:2])]
    lay, kq = Counter(), []
    for _ in anh:
        # can bac hai: phan chup nhieu duoc nhieu hon, nhung khong lan at phan ngan nhu cat banh
        k = max((k for k in doan if lay[k] < len(doan[k])), key=lambda k: (lay[k] == 0, math.sqrt(len(doan[k])) / (lay[k] + 1), doan[k][lay[k]]["diem"]))
        kq.append(doan[k][lay[k]])
        lay[k] += 1
    return kq


def chu_ly_do(s):
    """Ly do bi loai luu bang ma de doi ngon ngu duoc. File save cu luu san cau tieng Viet thi giu nguyen."""
    if s == "soft":
        return L("Out of focus or motion blur", "Mờ nét hoặc bị nhòe")
    if s.startswith("dup|"):
        _, ten, nham = s.split("|")
        return L(f"Duplicate of {ten}", f"Trùng với {ten}") + (L(", eyes closed", ", nhắm mắt") if nham == "1" else "")
    return s


def moc_sao(n):
    """Trong n anh khong loi cua mot tab, bao nhieu anh duoc tu 1, 2, 3, 4, 5 sao tro len."""
    return [min(n, max(san, math.ceil(muc * n))) for muc, san in zip(MUC, SAN)]


def sao(i, n):
    """So sao cua anh dung thu i trong n anh khong loi."""
    return sum(i < g for g in moc_sao(n))


def pheu(anh):
    """Gan a['tang'] (so sao, 0 chi danh cho anh trung hoac mo that) va a['thu_tu'] trong tab. Tra ve {ten: vi sao 0 sao}.
    Anh con lai xep thu tu sao cho phan nao cua buoi tiec cung co mat som, roi toi dep nhat."""
    ly_do = {}
    for tab in dict.fromkeys(a["tab"] for a in anh):
        v = [a for a in anh if a["tab"] == tab]
        con = {}
        for c in gom_chum(v):
            d = dai_dien(c)
            con[d["ten"]] = d
            for a in c:
                if a is not d:
                    ly_do[a["ten"]] = f"dup|{d['ten']}|{int(a['nham'] > d['nham'])}"
        for a in [a for a in con.values() if a["nhoe"]]:
            del con[a["ten"]]
            ly_do[a["ten"]] = "soft"
        for a in v:
            a["tang"], a["thu_tu"] = 0, 0
        for i, a in enumerate(_thu_tu(list(con.values()))):
            a["tang"], a["thu_tu"] = sao(i, len(con)), i
    return ly_do


def chon(anh, n):
    """Lay n anh theo hang sao: tab nao cung du mot bo cuc (3 anh) truoc, phan con lai chia theo so anh cua tab.
    Trong tab lay anh nhieu sao truoc, thieu moi xuong it sao hon."""
    kho, tong = {}, Counter(a["tab"] for a in anh)
    for a in sorted((a for a in anh if a["tang"]), key=lambda a: a["thu_tu"]):
        kho.setdefault(a["tab"], []).append(a)
    lay = Counter()
    for _ in range(min(n, sum(map(len, kho.values())))):
        t = max((t for t in kho if lay[t] < len(kho[t])), key=lambda t: (lay[t] < 3, -lay[t] if lay[t] < 3 else tong[t] / (lay[t] + 1)))
        lay[t] += 1
    co = {a["ten"] for t, v in kho.items() for a in v[:lay[t]]}
    return [a for a in anh if a["ten"] in co]


def tom_tat_doan(anh, chon_roi):
    """[(khoang gio, so anh chup, so anh chon)]"""
    ten, kq = {a["ten"] for a in chon_roi}, []
    for d in sorted({a["doan"] for a in anh}):
        v = [a for a in anh if a["doan"] == d]
        gio = [datetime.fromtimestamp(a["gio"]).strftime("%H:%M") for a in (v[0], v[-1])] if all(a["gio"] for a in v) else [v[0]["ten"], v[-1]["ten"]]
        kq.append((" - ".join(gio), len(v), sum(a["ten"] in ten for a in v)))
    return kq
