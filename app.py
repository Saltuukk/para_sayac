import cv2
import numpy as np
import streamlit as st

from coins import detect_coins
from banknotes import load_refs, detect_banknotes, banknotlari_bul
from main import kucult, banknot_ciz, para_ciz

st.set_page_config(page_title="Para Sayacı", layout="wide")
st.title("Para Sayacı")
st.caption("Görüntüden madeni ve kağıt para tespit edip toplam tutarı hesaplar.")


@st.cache_resource
def referanslar():
    return load_refs()


mod = st.radio("Mod", ["Hepsi", "Kağıt para", "Madeni para"], horizontal=True)
dosya = st.file_uploader("Fotoğraf yükle", type=["jpg", "jpeg", "png"])

if dosya is None:
    st.info("Masaya düz ve yukarıdan çekilmiş, paraların birbirine değmediği bir fotoğraf yükle.")
    st.stop()

img = cv2.imdecode(np.frombuffer(dosya.read(), np.uint8), cv2.IMREAD_COLOR)
if img is None:
    st.error("Görüntü okunamadı.")
    st.stop()
img = kucult(img)

cikti = img.copy()
calisma = img.copy()   # madeni para aramasında banknotlar karartılır
toplam = 0.0
notlar, paralar = [], []

if mod in ("Hepsi", "Kağıt para"):
    notlar, t = detect_banknotes(img, referanslar())
    toplam += t
    banknot_ciz(cikti, notlar)
    for kutu, deger, yuz, puan in notlar:
        cv2.fillPoly(calisma, [kutu.astype(np.int32)], (0, 0, 0))

if mod == "Madeni para":
    # Sadece madeni para modunda da banknotları karart (değerlerini sayma)
    for kutu, _, _, _ in detect_banknotes(img, referanslar())[0]:
        cv2.fillPoly(calisma, [kutu.astype(np.int32)], (0, 0, 0))

if mod in ("Hepsi", "Madeni para"):
    paralar, t = detect_coins(calisma)
    toplam += t
    para_ciz(cikti, paralar)

sol, sag = st.columns([2, 1])
with sol:
    st.image(cv2.cvtColor(cikti, cv2.COLOR_BGR2RGB), caption="Sonuç")
with sag:
    st.metric("Toplam", f"{toplam:.2f} TL")
    ok, buf = cv2.imencode(".jpg", cikti)
    if ok:
        st.download_button("Sonucu indir (JPG)", buf.tobytes(),
                           file_name="sonuc.jpg", mime="image/jpeg")
    if notlar:
        st.subheader("Banknotlar")
        for kutu, deger, yuz, puan in notlar:
            if deger:
                st.write(f"{deger} TL ({yuz} yüz, puan {puan})")
            else:
                st.write(f"Tanınamadı (puan {puan})")
    if mod != "Kağıt para":
        st.subheader("Madeni paralar")
        st.write(f"{len(paralar)} adet")

with st.expander("Ara adımlar"):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bulanik = cv2.GaussianBlur(gri, (7, 7), 0)
    _, maske = cv2.threshold(bulanik, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    c1, c2, c3 = st.columns(3)
    c1.image(gri, caption="Gri")
    c2.image(bulanik, caption="Bulanık")
    c3.image(maske, caption="Otsu maskesi")
