"""Tach nguoi khoi nen bang Apple Vision, ngay tren may. Mat na chi nam trong bo nho; anh goc khong doi."""
import threading
import traceback
from collections import OrderedDict
from io import BytesIO

import cv2
import numpy as np
from PIL import Image

import phan_tich as pt

CANH = 1536  # canh dai cua ban de tach; mep toc duoc tinh o co nay roi phong theo anh
SO_NHO = 24  # so mat na giu trong bo nho, khoang 5 MB moi anh
_nho, _khoa = OrderedDict(), threading.Lock()


def co_vision():
    return pt.Vision is not None and hasattr(pt.Vision, "VNGeneratePersonSegmentationRequest")


def _vision(im):
    """Mat na chu the 0-255 co bang im, None neu khong thay ai. macOS 14 tro len: tach chu the, mep gon hon. macOS 13: tach nguoi."""
    if not co_vision():
        return None
    V, buf = pt.Vision, BytesIO()
    im.save(buf, "JPEG", quality=95)
    d = buf.getvalue()
    with pt.objc.autorelease_pool():
        try:
            h = V.VNImageRequestHandler.alloc().initWithData_options_(pt.NSData.dataWithBytes_length_(d, len(d)), pt.NSDictionary.dictionary())
            m = None
            if hasattr(V, "VNGenerateForegroundInstanceMaskRequest"):
                yc = V.VNGenerateForegroundInstanceMaskRequest.alloc().init()
                ok, _ = h.performRequests_error_([yc], None)
                if ok and yc.results():
                    o = yc.results()[0]
                    pb, _ = o.generateScaledMaskForImageForInstances_fromRequestHandler_error_(o.allInstances(), h, None)
                    m = pb and (pt.doc_pb(pb, np.float32) * 255).clip(0, 255).round().astype(np.uint8)
            if m is None:
                yc = V.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None)  # pyobjc cam init() o lop nay
                yc.setQualityLevel_(0)  # accurate
                yc.setOutputPixelFormat_(1278226488)  # L008
                ok, _ = h.performRequests_error_([yc], None)
                if ok and yc.results():
                    m = pt.doc_pb(yc.results()[0].pixelBuffer(), np.uint8).copy()
        except Exception:
            traceback.print_exc()
            return None
    return None if m is None else cv2.resize(m, im.size, interpolation=cv2.INTER_LINEAR)


def _min_toc(I, m):
    """Giai o canh 768 cho nhanh, roi dung he so mau cua tung vung (alpha = a.I + b) keo len co that de con du soi toc."""
    h, w = m.shape
    t = 768 / max(h, w)
    if t >= 1:
        return _giai(I, m)[0]
    co = (round(w * t), round(h * t))
    nho = cv2.resize(m, co, interpolation=cv2.INTER_AREA)
    thap, a, b, tin = _giai(cv2.resize(I, co, interpolation=cv2.INTER_AREA), nho)
    if a is None:
        return m
    len_ = lambda v: cv2.resize(v, (w, h), interpolation=cv2.INTER_LINEAR)
    cao = ((len_(a) * I).sum(-1) + len_(b)).clip(0, 1)
    tin = len_(tin)
    return tin * cao + (1 - tin) * m


def _giai(I, m):
    """Mep toc: closed-form matting (Levin 2008), giai trong dai hep quanh mep, tich ma tran bang loc hop nen khong can thu vien them.
    I: anh 0-1, m: mat na 0-1. Hai ben mep cung mau thi khong doan, giu mat na cua Vision.
    Tra ve (alpha, a, b, do tin)."""
    w = I.shape[1]
    e = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    k = max(3, int(min(I.shape[:2]) * .022)) | 1
    trong, ngoai = cv2.erode(m, e(k)) > .94, cv2.dilate(m, e(2 * k + 1)) < .05
    dai = ~(trong | ngoai)
    if not dai.any():
        return m, None, None, None
    y, x = np.where(dai)
    o = np.s_[max(0, y.min() - 3):y.max() + 4, max(0, x.min() - 3):x.max() + 4]
    toan, I0, m0 = m.copy(), I, m
    I, m, dai = I[o], m[o], dai[o]
    hop = lambda v: cv2.boxFilter(v, -1, (3, 3), borderType=cv2.BORDER_REFLECT)
    tb = hop(I)
    S = np.empty((*I.shape, 3), np.float32)
    for i in range(3):
        for j in range(i, 3):
            S[..., i, j] = S[..., j, i] = hop(I[..., i] * I[..., j]) - tb[..., i] * tb[..., j] + (1e-5 if i == j else 0)
    S = np.linalg.inv(S)

    def he_so(p):
        tp = hop(p)
        c = hop(I * p[..., None]) - tb * tp[..., None]
        a = np.einsum("...ij,...j", S, c)
        return hop(a), hop(tp - (a * tb).sum(-1))

    def nhan(p):  # Laplacian x p
        a, b = he_so(p)
        return p - (a * I).sum(-1) - b

    p = np.where(trong[o], 1, np.where(ngoai[o], 0, m)).astype(np.float32)
    r = -nhan(p) * dai
    d, rr = r.copy(), float((r * r).sum())
    dau = rr
    for _ in range(80):
        if rr < 1e-5 * dau or rr < 1e-9:
            break
        q = nhan(d) * dai
        t = rr / max(1e-12, float((d * q).sum()))
        p += t * d
        r -= t * q
        moi = float((r * r).sum())
        d, rr = r + moi / rr * d, moi
    toan[o] = p = p.clip(0, 1)
    A, B = np.zeros_like(I0), m0.copy()  # ngoai vung mep: alpha = mat na
    A[o], B[o] = he_so(p)
    mo = lambda v: cv2.GaussianBlur(v, (0, 0), w * .03)
    ben = lambda c: mo(I0 * c[..., None]) / (mo(c)[..., None] + 1e-3)
    khac = np.abs(ben((cv2.erode(m0, np.ones((5, 5))) > .98).astype(np.float32)) - ben((cv2.dilate(m0, np.ones((9, 9))) < .03).astype(np.float32))).mean(2)
    tin = np.clip((khac - .18) / .2, 0, 1)
    return tin * toan + (1 - tin) * m0, A, B, tin


def _mau_that(I, a):
    """Mau cua rieng nguoi o cho mep trong suot (blur-fusion, Forte 2021), de mep khong dinh mau nen cu."""
    F, B = I, I
    for r in (max(5, I.shape[1] // 17) | 1, 7):
        mo = lambda v: cv2.blur(v, (r, r))
        ta, A = mo(a), a[..., None]
        tF = mo(F * A) / (ta[..., None] + 1e-5)
        tB = mo(B * (1 - A)) / ((1 - ta)[..., None] + 1e-5)
        F, B = (tF + A * (I - A * tF - (1 - A) * tB)).clip(0, 1), tB
    return F


class Tach:
    """mat: mat na (L). bu: phan mau cong them o mep, lech 128 (RGB). hop: khung bao nguoi, 0-1."""

    def __init__(self, im, m):
        I = np.asarray(im, np.float32) / 255
        a = _min_toc(I, m.astype(np.float32) / 255)
        a = np.where(a < .02, 0, np.where(a > .98, 1, a)).astype(np.float32)
        self.mat = Image.fromarray((a * 255).round().astype(np.uint8))
        lech = (_mau_that(I, a) - I) * ((a > 0) & (a < 1))[..., None]
        self.bu = Image.fromarray((lech * 127 + 128).round().astype(np.uint8))
        y, x = np.where(a > .5)
        h, w = a.shape
        self.hop = (x.min() / w, y.min() / h, (x.max() + 1) / w, (y.max() + 1) / h)

    def cat(self, c, co):
        """(mat na, phan bu mau) cua vung cat c = (x0, y0, x1, y1) 0-1, thu phong ve co."""
        w, h = self.mat.size
        hop = (c[0] * w, c[1] * h, c[2] * w, c[3] * h)
        return self.mat.resize(co, Image.Resampling.BICUBIC, box=hop), self.bu.resize(co, Image.Resampling.BILINEAR, box=hop)


def tach(a, chi_nho=False):
    """Tach cua anh a, None neu khong tach duoc. chi_nho: chi lay neu da tinh roi, chua tinh thi tra ve False."""
    p = a["path"]
    ma = str(p), p.stat().st_mtime if p.exists() else 0
    if chi_nho:
        return _nho.get(ma, False)
    with _khoa:
        if ma in _nho:
            _nho.move_to_end(ma)
            return _nho[ma]
        im = pt.mo_anh(p, (CANH, CANH))
        im.thumbnail((CANH, CANH), Image.Resampling.LANCZOS)
        m = _vision(im)
        _nho[ma] = Tach(im, m) if m is not None and (m > 127).mean() > .003 else None
        while len(_nho) > SO_NHO:
            _nho.popitem(last=False)
        return _nho[ma]


def nguoi(im, t, c):
    """Nguoi trong anh da cat im (vung cat c), dang RGBA voi mau mep da sua."""
    mat, bu = t.cat(c, im.size)
    kq = Image.fromarray((np.asarray(im).astype(np.int16) + (np.asarray(bu).astype(np.int16) - 128) * 2).clip(0, 255).astype(np.uint8))
    kq.putalpha(mat)
    return kq
