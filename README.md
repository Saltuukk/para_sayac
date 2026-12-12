\# Para Sayacı



Bir fotoğraftaki madeni ve kağıt paraları tespit edip toplam tutarı hesaplayan görüntü işleme projesi (Python + OpenCV).



\## Yöntemler



\*\*Madeni para\*\*

\- Gri tonlama + median blur, ardından Hough çember dönüşümü ile para bulma

\- Bimetal (iki renkli) para tespiti: merkez ile halka arasındaki HSV doygunluk farkı, bimetal olanlar 1 TL kabul edilir

\- Çap ölçümü: Hough çemberi gölgeli paralarda kaydığı için paranın gerçek alanından (Otsu + bağlı bileşen) eşdeğer yarıçap hesaplanır

\- Ölçek: bulunan 1 TL paralarının ortanca yarıçapı

\- 25 kuruş / 50 kuruş ayrımı, 1 TL yarıçapına oranla yapılır



\*\*Kağıt para\*\*

\- Otsu eşikleme + morfolojik açma/kapama ile banknotları zeminden ayırma

\- Kontur, en/boy oranı filtresi, `minAreaRect` ve perspektif düzeltme ile banknotu düzleştirme

\- ORB özellik eşleştirme ile 12 referansa (6 değer, ön ve arka yüz) karşı sınıflandırma

\- Karar kuralı: en iyi puan en az 50 olmalı ve ikinci en iyiden en az 1.4 kat büyük olmalı, aksi halde banknot "tanınamadı" sayılır



\## Kurulum



```

python -m venv .venv

.venv\\Scripts\\activate

pip install -r requirements.txt

```



\## Kullanım



Komut satırı:



```

python main.py --image test/mixed1.jpg --mode all

```



`--mode` seçenekleri: `coins`, `banknotes`, `all`. Sonuç `output/sonuc.jpg` olarak kaydedilir.



Web arayüzü:



```

streamlit run app.py

```



\## Proje Yapısı



```

coins.py        madeni para tespiti

banknotes.py    kağıt para tespiti

main.py         komut satırı arayüzü

app.py          Streamlit arayüzü

references/     banknot referans görselleri (5.jpg arka yüz, 5\_on.jpg ön yüz)

test/           test fotoğrafları

kaynak/         referansların çıkarıldığı ham fotoğraflar

\*.ipynb         geliştirme notebook'ları

```



\## Test Sonuçları



| Fotoğraf | Mod | Gerçek | Program | Not |

|---|---|---|---|---|

| coins1.jpg | coins | 19.50 TL | 19.50 TL | 22 madeni para, ilk denemede 19.25 TL çıktı (aşağıya bak) |

| notes1.jpg | banknotes | 385 TL | 385 TL | 6 banknot |

| mixed1.jpg | all | 395.25 TL | 395.25 TL | 6 banknot + 12 madeni para |



Not: Her sonuç tek bir fotoğrafa dayanıyor, genel bir doğruluk oranı değildir.



\## Karşılaşılan Sorunlar ve Çözümler



\- \*\*50 kuruş, 25 kuruş sanıldı:\*\* Hough çemberi gölgeli bir paranın yarıçapını küçük buldu (19.25 TL). Çap, Hough yerine paranın gerçek alanından hesaplanınca düzeldi.

\- \*\*Banknotun ön yüzü tanınmadı:\*\* Referanslar yalnızca arka yüzdü, 50 TL'nin ön yüzü eşleşmedi. Ön yüz referansları eklendi.

\- \*\*Ön yüzlerde ortak desen:\*\* Tüm banknotların ön yüzünde aynı portre ve yıldız var. Doğru ve ikinci en iyi puan birbirine yaklaştı (100 TL'de 249 ve 162). Oran eşiği 2.0'dan 1.4'e indirildi.

\- \*\*Masa kenarı banknot sanıldı:\*\* En/boy oranı filtresi (1.5 - 3.0) eklendi.

\- \*\*Sadece madeni para modunda banknot baskıları para sanıldı:\*\* Bu modda da banknotlar bulunup karartılıyor, değerleri toplama eklenmiyor.

\- \*\*Bitişik banknotlar tek nesne:\*\* Birbirine değen banknotlar tek kutu olarak bulunuyor. `test/notes\_zor.jpg` bu durumu gösterir.



\## Sınırlılıklar



\- Madeni para tespiti için sahnede en az bir 1 TL (bimetal) para olmalı, ölçek ondan alınıyor

\- Birbirine değen para ve banknotlar ayrılamıyor

\- Referansı olmayan tertip (seri) banknotlar tanınmayabilir

\- Banknot eşikleri (50 puan, 1.4 oran) birkaç fotoğrafa göre seçildi

\- Parlak zeminler ve yansımalar çember tespitini bozabilir

