# Ortak Veri Paketi — Federe Öğrenme Tabanlı Saldırı Tespiti (TLS + İstemci Kimlik Doğrulaması)

**Bilgisayar Güvenliği Temelleri · Dönem Ödevi** — sürüm 1.0 (25.11.2026)

Bu paket, ödev föyünde tanımlanan **ortak örneklemi** ve **ortak yapılandırma dosyasını** içerir. Tüm gruplar aynı verilerle ve aynı ön işleme parametreleriyle çalışır. Veri setinden kendi alt kümenizi oluşturmayınız.

## Paket içeriği

```
FL_TLS_Ortak_Veri_v1/
├── README.md                  ← bu dosya
├── ortak_yapilandirma.json    ← ölçekleme parametreleri, özellik listesi, model / FL / deney ayarları
├── veri_yukle.py              ← (isteğe bağlı) yükleme + ölçekleme + SHA-256 denetimi yardımcısı
├── SHA256SUMS.txt             ← dosya bütünlüğü için sağlama toplamları
└── veri/
    ├── train.csv              ← 40.000 kayıt (20.000 Normal / 20.000 Saldırı) → istemcilere bölünecek
    ├── val.csv                ←  5.000 kayıt ( 2.500 /  2.500) → yalnızca koordinatör sunucuda
    └── test.csv               ←  5.000 kayıt ( 2.500 /  2.500) → yalnızca koordinatör sunucuda
```

## Veri seti özeti

| | Toplam | Normal (0) | Saldırı (1) |
|---|---:|---:|---:|
| `train.csv` (%80) | 40.000 | 20.000 | 20.000 |
| `val.csv` (%10) | 5.000 | 2.500 | 2.500 |
| `test.csv` (%10) | 5.000 | 2.500 | 2.500 |
| **Toplam** | **50.000** | **25.000** | **25.000** |

- **Kaynak:** CICIoT2023, resmî `MERGED_CSV` sürümü (63 dosya, 45.019.243 kayıt).
- **Örnekleme:** Normal (`BENIGN`) ve saldırı kayıtlarından ayrı ayrı, tohum **42** ile iadesiz rastgele 25.000'er kayıt seçilmiştir. Sonsuz/eksik değer içeren kayıtlar ve hem Normal hem Saldırı etiketiyle görülen özellik vektörleri çıkarılmıştır. 50.000 kaydın her biri benzersizdir; bölümler arasında yinelenen kayıt yoktur.
- **Bölme:** Etikete göre tabakalı %80/%10/%10, tohum 42. Bölme sabittir; bütün deneylerde ve bütün tohumlarda (42, 43, 44) aynı `test.csv` kullanılır.
- **Saldırı içeriği:** CICIoT2023'teki 33 saldırı türünün tamamı doğal oranlarıyla yer alır (DDoS %74,1 · DoS %17,3 · Mirai %6,1 · Recon %1,5 · Spoofing %1,0 · Web ve Brute Force <%0,1).

### Sütunlar

| Sütun | Açıklama |
|---|---|
| `sample_id` | Kayıt numarası (1–50.000). **Özellik değildir.** |
| 39 özellik sütunu | `Header_Length`, `Protocol Type`, … `Variance` (özgün CICIoT2023 adlarıyla; tam ve sıralı liste: `ortak_yapilandirma.json → preprocessing.features`) |
| `attack_type` | Özgün CICIoT2023 etiketi (`BENIGN`, `DDOS-ICMP_FLOOD`, …). Yalnızca sonuç analizi içindir. **Modele girdi olarak verilmez.** |
| `label` | İkili hedef: **0 = Normal (Benign)**, **1 = Saldırı (Attack)**. Pozitif sınıf 1'dir. |

## Uyulması zorunlu kurallar

1. Yalnızca bu paketteki `train.csv`, `val.csv` ve `test.csv` kullanılır; ham veri setinden ek kayıt alınmaz, bölme yeniden yapılmaz.
2. **İstemcilere yalnızca `train.csv` bölünür.** `val.csv` ve `test.csv` koordinatör sunucuda tutulur, sunucu tarafı (merkezi) değerlendirmede kullanılır, istemcilere dağıtılmaz ve eğitimde kullanılmaz. Bu varsayımı tehdit modelinizde belirtiniz.
3. **Test kümesine model, hiperparametre ya da savunma seçimi için başvurmayınız;** izleme ve seçim için `val.csv` kullanılır.
4. **Ölçekleme parametrelerini yeniden hesaplamayınız.** Tüm bölümlere ve tüm istemcilere `ortak_yapilandirma.json` içindeki `mean` ve `scale` değerleri aynen uygulanır: `x' = (x − mean) / scale`. Bu değerler yalnızca `train.csv`'den hesaplanmıştır.
5. Girdi olarak `preprocessing.features` listesindeki **39 özellik, listedeki sırayla** kullanılır (`input_dim = 39`). `sample_id`, `attack_type` ve `label` girdi değildir.
6. Etiket değiştirme (Aşama D) yalnızca **1 numaralı istemcinin yerel eğitim verisine** uygulanır; `val.csv` ve `test.csv` hiçbir koşulda değiştirilmez.
7. Paketteki dosyaları değiştirmeyiniz. Teslimden önce `SHA256SUMS.txt` ile doğrulama yapınız.

## Ortak yapılandırma (`ortak_yapilandirma.json`)

| Bölüm | İçerik |
|---|---|
| `dataset` | Dosya yolları, SHA-256 değerleri, etiket eşlemesi, bölüm sayıları |
| `split` | Tohum 42, %80/%10/%10, `val`/`test` yalnızca sunucuda |
| `preprocessing` | 39 özelliğin sıralı listesi, her özellik için `mean` ve `scale` (std, ddof=0) |
| `model` | MLP 39–64–32–1, ReLU, tek logit, `BCEWithLogitsLoss`, karar kuralı `sigmoid(logit) ≥ 0,5` → Saldırı |
| `central_training` | E1: Adam, lr 0,001, batch 128, 10 epoch |
| `federated` | Flower **1.44.0**, 1 sunucu + 4 istemci (1–4), 10 tur, turda 1 yerel epoch, FedAvg (örnek sayısıyla ağırlıklı) |
| `partitioning` | IID ve Non-IID istemci dağılımları (aşağıdaki tablo) |
| `poisoning` | İstemci 1, Saldırı→Normal etiket değiştirme, %30 / %60 / %100 |
| `seeds` | Varsayılan 42; E3–E6 için 42, 43, 44 |
| `experiments` | E1–E6 deney matrisi |

Flower sürümünü bağımlılık kilidinizde sabitleyiniz (ör. `requirements.txt` içinde `flwr==1.44.0`).

## İstemcilere bölme

İstemci bölüştürmesini kendi betiğinizle, kayıt altına alınan tohumla yapınız ve betiği teslim ediniz. Aynı tohumda temiz, zehirlenmiş ve savunmalı koşular aynı bölüştürmeyi kullanmalıdır.

**IID:** Her istemciye 10.000 kayıt (5.000 Normal + 5.000 Saldırı).

**Non-IID (föydeki örnek oranlar):** 40.000 eğitim kaydının tamamını eşit büyüklükte dört istemciye dağıtır.

| İstemci | Normal oranı | Normal | Saldırı | Toplam |
|---:|---:|---:|---:|---:|
| 1 | %20 | 2.000 | 8.000 | 10.000 |
| 2 | %40 | 4.000 | 6.000 | 10.000 |
| 3 | %60 | 6.000 | 4.000 | 10.000 |
| 4 | %80 | 8.000 | 2.000 | 10.000 |

Farklı oranlar seçerseniz gerekçelendiriniz ve istemci başına kayıt/sınıf sayılarını raporunuzda tablo halinde veriniz.

## Hızlı başlangıç

```bash
python veri_yukle.py          # SHA-256 denetimi + bölüm boyutları
```

```python
from veri_yukle import yapilandirma, bolumu_yukle

cfg = yapilandirma()
X_tr, y_tr, df_tr = bolumu_yukle("train", cfg)   # ölçeklenmiş, float32, (40000, 39)
X_va, y_va, _     = bolumu_yukle("val", cfg)     # yalnızca sunucu tarafında
X_te, y_te, _     = bolumu_yukle("test", cfg)    # yalnızca sunucu tarafında, nihai değerlendirme

# PyTorch'a aktarma örneği
# import torch
# from torch.utils.data import TensorDataset
# ds = TensorDataset(torch.from_numpy(X_tr), torch.from_numpy(y_tr).unsqueeze(1))
```

`veri_yukle.py` kullanmak zorunlu değildir; kendi yükleyicinizi yazarsanız aynı özellik sırasını ve aynı `mean`/`scale` değerlerini kullanınız. İstemci bölüştürmesini yaptıktan sonra ham veriyi değil, yalnızca model güncellemelerini sunucuya gönderiniz.

## Bütünlük denetimi

```bash
# Linux / macOS
sha256sum -c SHA256SUMS.txt
```

```powershell
# Windows PowerShell (paket klasöründe) — her satırda True görülmelidir
Get-Content SHA256SUMS.txt | % { $h,$f = $_ -split '\s+',2; "{0}  {1}" -f $f, ((Get-FileHash $f -Algorithm SHA256).Hash -eq $h) }
```

## Bilgi notları

- Örneklemde `IPv` ile `LLC`, `AVG` ile `Tot size` sütunları aynı değerleri taşır. Karşılaştırılabilirlik için 39 özelliğin tamamı girdi olarak kullanılır; isterseniz raporunuzda bu durumu tartışabilirsiniz.
- Bazı özellikler (ör. `Telnet`, `SMTP`, `IRC`) çok seyrek sıfır dışı değer alır; ölçekleme sonrası bu sütunlarda büyük mutlak değerler görülmesi normaldir.
- Ölçekleme parametrelerinin gerçek bir federe kurulumda ham veri paylaşılmadan nasıl elde edilebileceği ve ön işleme tercihlerinin veri sızıntısı açısından sonuçları, raporda tartışmanız beklenen konulardandır.

## Kaynak ve atıf

Veri seti: Canadian Institute for Cybersecurity, CICIoT2023 — <https://www.unb.ca/cic/datasets/iotdataset-2023.html>

> E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu, A. A. Ghorbani, "CICIoT2023: A Real-Time Dataset and Benchmark for Large-Scale Attacks in IoT Environment," *Sensors*, 23(13):5941, 2023. doi:10.3390/s23135941

Raporunuzun kaynakçasında bu çalışmaya atıf yapınız.
