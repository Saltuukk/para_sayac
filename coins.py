import cv2
import numpy as np

ESIK_BIMETAL = 10


def _halka_doygunluk(hsv, shape, x, y, r_ic, r_dis):
    maske = np.zeros(shape, np.uint8)
    cv2.circle(maske, (x, y), r_dis, 255, -1)
    cv2.circle(maske, (x, y), r_ic, 0, -1)
    return cv2.mean(hsv[:, :, 1], mask=maske)[0]


def _bimetal_mi(hsv, shape, x, y, r):
    merkez = _halka_doygunluk(hsv, shape, x, y, 0, int(r * 0.5))
    halka = _halka_doygunluk(hsv, shape, x, y, int(r * 0.7), int(r * 0.92))
    return (halka - merkez) > ESIK_BIMETAL


def _gercek_yaricap(gray, x, y, r):
    R = int(r * 1.25)
    maske = np.zeros(gray.shape, np.uint8)
    cv2.circle(maske, (x, y), R, 255, -1)
    bolge = cv2.bitwise_and(gray, gray, mask=maske)
    degerler = gray[maske > 0]
    esik, _ = cv2.threshold(degerler.reshape(-1, 1), 0, 255,
                            cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    para = ((bolge > esik) & (maske > 0)).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(para)
    if n < 2:
        return float(r)
    alan = stats[1:, cv2.CC_STAT_AREA].max()
    return float(np.sqrt(alan / np.pi))


def detect_coins(img):
    """Döndürür: ([(x, y, r, değer), ...], toplam)"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    blur = cv2.medianBlur(gray, 7)

    circles = cv2.HoughCircles(blur, cv2.HOUGH_GRADIENT, dp=1.2, minDist=30,
                               param1=100, param2=40, minRadius=15, maxRadius=80)
    if circles is None:
        return [], 0.0
    circles = np.round(circles[0]).astype(int)

    bimetal = [_bimetal_mi(hsv, gray.shape, x, y, r) for x, y, r in circles]
    alan_r = [_gercek_yaricap(gray, x, y, r) for x, y, r in circles]

    if not any(bimetal):
        return [], 0.0   # 1 TL yoksa ölçek bilinemez (bilinen sınırlılık)

    r_1tl = float(np.median([a for a, b in zip(alan_r, bimetal) if b]))
    esik = r_1tl * ((23.85 + 20.5) / 2) / 26.15

    sonuc, toplam = [], 0.0
    for (x, y, r), a, b in zip(circles, alan_r, bimetal):
        deger = 1.00 if b else (0.50 if a > esik else 0.25)
        toplam += deger
        sonuc.append((int(x), int(y), int(r), deger))
    return sonuc, toplam
