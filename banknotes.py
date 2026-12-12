import glob
import os
import cv2
import numpy as np

W, H = 600, 300
HEDEF = np.array([[0, 0], [W, 0], [W, H], [0, H]], dtype="float32")
MIN_PUAN = 50     # en iyi eşleşme en az bu kadar olmalı
MIN_ORAN = 1.4    # en iyi puan, ikinciden en az bu kadar kat büyük olmalı

_orb = cv2.ORB_create(nfeatures=2000)
_bf = cv2.BFMatcher(cv2.NORM_HAMMING)


def kose_sirala(pts):
    """Köşeleri sırala: sol-üst, sağ-üst, sağ-alt, sol-alt."""
    pts = pts.reshape(4, 2).astype("float32")
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)],
                     pts[np.argmax(s)], pts[np.argmax(d)]], dtype="float32")


def banknotlari_bul(img, uzun_kenar=1600):
    """Döndürür: [(kutu, düzleştirilmiş_görüntü), ...]
    kutu: orijinal fotoğraf koordinatlarında 4 köşe."""
    oran = min(1.0, uzun_kenar / max(img.shape[:2]))
    kucuk = cv2.resize(img, None, fx=oran, fy=oran) if oran < 1 else img

    gray = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    _, maske = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = np.ones((9, 9), np.uint8)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, k, iterations=2)
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, k, iterations=2)

    boy = int(min(kucuk.shape[:2]) * 0.055) | 1
    buyuk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (boy, boy))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, buyuk)

    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_alan = 0.01 * kucuk.shape[0] * kucuk.shape[1]
    konturlar = [c for c in konturlar if cv2.contourArea(c) > min_alan]

    sonuc = []
    for c in konturlar:
        kutu = kose_sirala(cv2.boxPoints(cv2.minAreaRect(c)))
        genislik = np.linalg.norm(kutu[1] - kutu[0])
        yukseklik = np.linalg.norm(kutu[3] - kutu[0])
        en_boy = max(genislik, yukseklik) / max(min(genislik, yukseklik), 1)
        if not 1.5 <= en_boy <= 3.0:
            continue
        if genislik < yukseklik:
            kutu = np.roll(kutu, -1, axis=0)
        M = cv2.getPerspectiveTransform(kutu, HEDEF)
        duz = cv2.warpPerspective(kucuk, M, (W, H))
        sonuc.append(((kutu / oran).astype(int), duz))
    return sonuc


def load_refs(klasor="references"):
    """50.jpg -> (50, 'arka'), 50_on.jpg -> (50, 'ön')"""
    refs = {}
    for yol in glob.glob(os.path.join(klasor, "*.jpg")):
        ad = os.path.splitext(os.path.basename(yol))[0]
        yuz = "ön" if ad.endswith("_on") else "arka"
        deger = int(ad.replace("_on", ""))
        g = cv2.resize(cv2.imread(yol, 0), (W, H))
        _, des = _orb.detectAndCompute(g, None)
        refs[(deger, yuz)] = des
    return refs


def _puanla(des, ref_des, oran=0.75):
    if des is None or ref_des is None:
        return 0
    eslesme = _bf.knnMatch(des, ref_des, k=2)
    iyi = [m for m, n in (p for p in eslesme if len(p) == 2)
           if m.distance < oran * n.distance]
    return len(iyi)


def siniflandir(duz, refs):
    """Döndürür: {değer: (puan, yüz)} -- her değerin en iyi yüzü.
    ORB dönüşe dayanıklı olduğu için 180 derece denemesine gerek yok."""
    gri = cv2.cvtColor(duz, cv2.COLOR_BGR2GRAY)
    _, des = _orb.detectAndCompute(gri, None)
    en_iyi = {}
    for (deger, yuz), rdes in refs.items():
        p = _puanla(des, rdes)
        if p > en_iyi.get(deger, (0, ""))[0]:
            en_iyi[deger] = (p, yuz)
    return en_iyi


def detect_banknotes(img, refs):
    """Döndürür: ([(kutu, değer veya None, yüz, puan), ...], toplam)"""
    sonuclar, toplam = [], 0
    for kutu, duz in banknotlari_bul(img):
        puanlar = siniflandir(duz, refs)
        sirali = sorted(puanlar.items(), key=lambda kv: kv[1][0], reverse=True)
        if not sirali:
            continue                  # hiçbir referansla eşleşme yok: banknot değil
        deger, (p1, yuz) = sirali[0]
        p2 = sirali[1][1][0] if len(sirali) > 1 else 0
        if p1 < MIN_PUAN:
            continue                  # hiçbir referansa benzemiyor: banknot değil
        if p1 >= MIN_ORAN * max(p2, 1):
            toplam += deger
            sonuclar.append((kutu, deger, yuz, p1))
        else:
            sonuclar.append((kutu, None, None, p1))   # benziyor ama emin değil
    return sonuclar, toplam
