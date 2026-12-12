import argparse
import os
import cv2
import numpy as np
from coins import detect_coins
from banknotes import load_refs, detect_banknotes, banknotlari_bul

UZUN_KENAR = 1600


def kucult(img):
    oran = UZUN_KENAR / max(img.shape[:2])
    return cv2.resize(img, None, fx=oran, fy=oran) if oran < 1 else img


def banknot_ciz(img, sonuclar):
    for kutu, deger, yuz, puan in sonuclar:
        kutu = kutu.astype(np.int32)
        cv2.polylines(img, [kutu], True, (255, 0, 255), 4)
        etiket = f"{deger} TL" if deger else "?"
        cx, cy = kutu.mean(axis=0).astype(int)
        (tw, th), _ = cv2.getTextSize(etiket, cv2.FONT_HERSHEY_SIMPLEX, 1.8, 5)
        org = (int(cx) - tw // 2, int(cy) + th // 2)
        cv2.rectangle(img, (org[0] - 8, org[1] - th - 8),
                      (org[0] + tw + 8, org[1] + 8), (255, 255, 255), -1)
        cv2.putText(img, etiket, org, cv2.FONT_HERSHEY_SIMPLEX, 1.8, (255, 0, 255), 5)


def para_ciz(img, paralar):
    for x, y, r, deger in paralar:
        cv2.circle(img, (x, y), r, (0, 255, 0), 3)
        cv2.putText(img, f"{deger:.2f}", (x - 35, y + 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True)
    p.add_argument("--mode", choices=["coins", "banknotes", "all"], default="all")
    args = p.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        raise SystemExit("Görüntü okunamadı: " + args.image)
    img = kucult(img)

    cikti = img.copy()
    calisma = img.copy()   # madeni para aramasında banknotlar karartılır
    toplam = 0.0

    if args.mode in ("banknotes", "all"):
        notlar, t = detect_banknotes(img, load_refs())
        toplam += t
        banknot_ciz(cikti, notlar)
        for kutu, deger, yuz, puan in notlar:
            print(f"Banknot: {deger} TL ({yuz}, puan {puan})" if deger
                  else f"Banknot: tanınamadı (puan {puan})")
            cv2.fillPoly(calisma, [kutu.astype(np.int32)], (0, 0, 0))

    if args.mode == "coins":
        # Sadece madeni para modunda da banknotları karart (değerlerini sayma)
        for kutu, _, _, _ in detect_banknotes(img, load_refs())[0]:
            cv2.fillPoly(calisma, [kutu.astype(np.int32)], (0, 0, 0))

    if args.mode in ("coins", "all"):
        paralar, t = detect_coins(calisma)
        toplam += t
        para_ciz(cikti, paralar)
        print(f"Madeni para: {len(paralar)} adet")

    print(f"TOPLAM: {toplam:.2f} TL")
    cv2.putText(cikti, f"Toplam: {toplam:.2f} TL", (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 0, 0), 5)

    os.makedirs("output", exist_ok=True)
    cv2.imwrite("output/sonuc.jpg", cikti)

    oran = 900 / cikti.shape[0]
    cv2.imshow("Sonuc (kapatmak icin bir tusa bas)",
               cv2.resize(cikti, None, fx=oran, fy=oran))
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
