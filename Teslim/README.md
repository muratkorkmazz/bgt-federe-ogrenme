# Federe öğrenmeyle IoT saldırı tespiti

Sekiz sayfalık **Rapor.pdf** ölçümleri yorumlar. **sonuclar/** teslim edilen 29 koşunun özgün çıktılarıdır. ZIP açıldığında `Teslim` ve `FL_TLS_Ortak_Veri_v1` klasörleri yan yana durmalıdır. Bu paket ortak CSV'leri ve yapılandırmayı içerir.

## Windows üzerinde çalıştırma

Python 3.12 (64 bit) ve PowerShell kullanın. Aşağıdaki komutları `Teslim` klasöründe yürütün. İlk kurulumda PyPI erişimi gerekir. Eğitim CPU üzerinde ve yerel soketlerle çalışır.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe experiment.py --quick
```

Kısa gösterim, sekiz kimlik/sertifika denetimini ve on turluk E3 koşusunu yürütür. Sonuçlar ve TLS akışı `canli_demo/` içinde oluşur. Eğitim her turda dört istemcinin tamamını bekler. Çalıştırma sırasında işletim sistemi 127.0.0.1 adresinde geçici port kullanımına izin vermelidir.

```powershell
.\.venv\Scripts\python.exe experiment.py
```

Tam koşu çıktıları `yeni_sonuclar/` içine yazılır. Özel bir klasör seçmek için `--out`, veri paketinin yerini belirtmek için `--data` kullanılır. Aynı çıktı klasörünü tekrar seçmek o klasördeki aynı adlı koşuları günceller. Paket içindeki özgün sonuçlardan PDF ve CSV dosyalarını yeniden üretmek için:

```powershell
.\.venv\Scripts\python.exe -m pip install -r rapor-requirements.txt
.\.venv\Scripts\python.exe report.py
```

Yeni tam koşunun raporunu oluşturmak için `report.py --results yeni_sonuclar --pdf YeniRapor.pdf` kullanın. PDF betiği Windows'un Calibri yazı tiplerini kullanır. `report.py` ayrıca ağ kayıtlarını PCAPNG biçimine aktarır. Yalnızca özgün ağ kayıtlarını yeniden çözümlemek için `python pcapng.py` yeterlidir.

## Kodun izlenmesi

| Dosya | Görevi |
|---|---|
| experiment.py | SHA-256 doğrulaması, eğitim verisini istemcilere bölme, dört bağımsız süreci başlatma, kimlik testleri ve deney matrisi |
| model.py | İleri geçiş, logit kaybı, gradyanlar, Adam ve test ölçütleri |
| security.py | Geçici ders CA’sı, sunucu sertifikası, anahtar kaydı, imzalı sınama ve TLS doğrulaması |
| wire.py | Yalnızca deneyin ilk istemcisine ait gerçek TCP akışının iki yönlü kaydı |
| evidence.py ve pcapng.py | Çerçeve sınırları, TLS kayıt türleri ve Wireshark Upper PDU aktarımı |
| report.py | Tohumlara göre sonuçların birleştirilmesi, eşleşmiş farklar, grafikler ve PDF |

Flower sürümü 1.44.0 olarak kilitlidir. FedAvg, Flower’ın `flwr.server.strategy.aggregate.aggregate` yordamını kullanır. Projenin soket ve kimlik katmanı özeldir. Trafiği Wireshark'ta açarken E2 yüklerini `data`, E3 kayıtlarını `tls` olarak inceleyin. Flower CLI veya gRPC başlatmaya gerek yoktur.

## Deneyleri doğrulama

- Ortak yapılandırma ve öğretim elemanının bölmeleri kardeş klasördedir. Önişleme parametreleri ve özellik sırası yapılandırmadan okunur. Föyün deney ayarları `experiment.py` ile `model.py` içinde sabittir. Dosya değişikliği SHA-256 kontrolünü durdurur.
- E1 merkezidir. E2/E3 aynı IID verisini ve 42 tohumunda aynı başlangıcı kullanır. E2 şifresiz, E3 TLS ile taşınır. E4’te normal oranları %20, %40, %60 ve %80’dir. E5 ve E6 oranları birinci istemcideki saldırı sınıfına uygulanır. E6 %0 temiz medyan kontrolüdür.
- `sonuclar/E3_42_0.json` gibi dosyalarda istemci dağılımı, doğrulama geçmişi, oturumlar, süre, gönderilen ve alınan baytlar ve son test ölçümleri bulunur. Dosya adının son sayısı etiket değiştirme yüzdesidir. `sonuclar/test.csv` tüm 29 test matrisini, `sonuclar/turlar.csv` 290 doğrulama satırını verir.
- `init_42.npz` gibi arşivlerde başlangıç tensörleri sıralıdır. Her `*_models.npz` dosyasındaki `rounds` dizisi 10 × 4.673 boyutundadır. Her satır sırasıyla W1, b1, W2, b2, W3, b3 içerir. Şekiller `experiment.SHAPES` içinde tanımlıdır.
- `sonuclar/kimlik.json` iki uçta dört kabulü, üç istemci reddini ve ayrı güvenilmeyen CA testini belgeler. Aynı klasördeki iki CRT yalnızca açık sertifikadır. Özel anahtarlar her çalıştırmada geçici olarak üretilir. İstemcilere kendi imza anahtarları verilir. Koordinatörün izin listesi bellektedir.
- `sonuclar/ag/E2` ve `E3` altındaki PCAPNG dosyaları uygulamanın kendi soketinden kaydettiği akıştan üretilmiştir. Özgün baytlar `up.bin` ve `down.bin` içindedir. Yön, port ve zaman damgaları `index.json`, açıklamalı kayıt ofsetleri `kayitlar.csv` içindedir. PCAPNG zaman damgası, ilgili kaydın son baytını içeren okumanın zamanıdır. Ethernet/IP/TCP başlıkları veya fiziksel paket boyları yeniden oluşturulmaz.
- `ortam.json` eğitimde kullanılan sürümleri ve donanım bilgisini içerir. Sayısal karşılaştırmalarda aynı tohumları kullanın. Süre, makine yüküyle değişebilir.

## Canlı savunma

Önce kısa gösterimi çalıştırın. `canli_demo/kimlik.json` içinde yanlış anahtar ile kayıtsız kimliğin farklı kararlarını inceleyin. Ardından `sonuclar/test.csv` içinde 42 tohumunda E3, E5 %100 ve E6 %100 satırlarının FN ve FP sütunlarını karşılaştırın. Rapordaki ortalama hesabında aynı tohum iki koşu arasında eşleştirilmiştir.

Kaynak kodu, deneylerin çalıştırılması, sonuçların denetlenmesi ve raporun yazımı için Codex kullanılmıştır.

