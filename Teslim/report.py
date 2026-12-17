"""Sonuç JSON'larından raporu ve ayrıntılı CSV tablolarını oluşturur."""
import argparse,csv,json,statistics as st
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pcapng import export

BASE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--results",type=Path,default=BASE/"sonuclar")
parser.add_argument("--pdf",type=Path,default=BASE/"Rapor.pdf")
args=parser.parse_args()
OUT=args.results
export(OUT/"ag")
runs=[json.loads(p.read_text(encoding="utf8")) for p in sorted(OUT.glob("E*.json"))]
groups={}
for run in runs:
    groups.setdefault((run["name"],run["rate"]),[]).append(run)
groups=dict(sorted(groups.items()))
assert len(runs)==29 and all(len(a["history"])==10 for a in runs)
for file,detail in [("test",False),("turlar",True)]:
    rows=[]
    for r in runs:
        for m in (r["history"] if detail else [r["test"]]):
            rows.append(dict(deney=r["name"],tohum=r["seed"],oran=r["rate"],**m))
    with (OUT/(file+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

for face,file in [("Body","calibri"),("Bold","calibrib")]:
    pdfmetrics.registerFont(TTFont(face,f"C:/Windows/Fonts/{file}.ttf"))
c=Canvas(str(args.pdf),pagesize=(595,842))
c.setTitle("Federe saldırı tespiti · CICIoT2023")
navy="#19354a"
teal="#087d78"
grey="#536674"
def ink(color):
    c.setFillColor(HexColor(color))
def label(x,y,s,size=11,bold=False,color=navy):
    ink(color)
    c.setFont("Bold" if bold else "Body",size)
    c.drawString(x,y,str(s))
def num(x,y,s,size=10):
    ink(navy)
    c.setFont("Body",size)
    c.drawRightString(x,y,str(s))
def page(i,section,title):
    if i>1: c.showPage()
    label(46,795,"BİLGİSAYAR GÜVENLİĞİ TEMELLERİ",10,True,teal)
    num(550,795,section.upper())
    c.setStrokeColor(HexColor("#bdd3d3"))
    c.line(46,782,550,782)
    label(46,741,title,25,True)
    label(46,32,"CICIoT2023   /   Federe öğrenme deney raporu",9,False,grey)
    num(550,32,f"{i} / 8")
    return 703
def para(y,s,x=46,width=500,size=12):
    for ln in simpleSplit(s,"Body",size,width):
        label(x,y,ln,size)
        y-=size*1.35
    return y-12
def head(y,s):
    label(46,y,s,16,True,teal)
    return y-24
def table(y,headers,rows,widths,fs=11,rh=26):
    x=46
    ink("#e6f2f1")
    c.rect(x,y-9,sum(widths),rh,fill=1,stroke=0)
    for j,(h,width) in enumerate(zip(headers,widths)):
        label(x+4,y,h,fs,True)
        x+=width
    for row in rows:
        y-=rh
        x=46
        for j,(v,width) in enumerate(zip(row,widths)):
            if j==0: label(x+4,y,v,fs)
            else: num(x+width-5,y,v,fs)
            x+=width
        c.setStrokeColor(HexColor("#d6e1e3"))
        c.line(46,y-8,x,y-8)
    return y-33
def fmt(v,n=2): return f"{v:.{n}f}".replace(".",",")
def name(key):
    k,rate=key
    return k+(f" %{round(rate*100)}" if k in ("E5","E6") else "")
def values(key,metric):
    return [100*r["test"][metric] for r in groups[key]]
def avg_sd(arr):
    return fmt(st.mean(arr))+((" ± "+fmt(st.stdev(arr))) if len(arr)>1 else "")

y=page(1,"Araştırma sorusu","Dört kurumla federe saldırı tespiti")
y=para(y,"Yetkili bir kurumun eğitim etiketleri bozulduğunda, ortak model kaç saldırıyı gözden kaçırır? Bu çalışma aynı 5.000 test kaydı üzerinde merkezi eğitimi, dört istemcili FedAvg’yi ve koordinat bazlı medyanı karşılaştırır.",size=15)
y=head(y-8,"Deneyin bulgusu")
y=para(y,"Temiz IID koşulunda FedAvg saldırıların ortalama %98,17’sini yakaladı. Bir kurumun tüm saldırı etiketleri normale çevrildiğinde bu oran %98,05’e düştü. Bu fark, model başına ortalama üç ek saldırının kaçması demektir. Aynı koşulda medyan toplulaştırma oranı %98,15’e çıkardı.")
y=head(y,"Veri ve karar hedefi")
y=para(y,"Dersin sabit örneklemi, CICIoT2023 IoT trafik kayıtlarından türetilmiştir. Pozitif sınıf saldırıdır. Her kayıt için tek bir karar üretilir. Özgün saldırı türleri ve kayıt numarası girdi listesinin dışında tutulur. [1, 2]")
y=table(y-6,["Bölüm","Normal","Saldırı","Kullanım"],[["Eğitim","20.000","20.000","Yerel öğrenme"],["Doğrulama","2.500","2.500","Tur sonu izleme"],["Test","2.500","2.500","Son değerlendirme"]],[110,90,90,211])
y=para(y,"Paketin beş SHA-256 özeti yükleme sırasında doğrulandı. Sabit test ve doğrulama kümelerini koordinatör okudu. Her tohumda değişenler modelin başlangıcı, istemci paylaşımı, eğitim sırası ve seçilen bozuk etiketlerdi.")
y=head(y,"Sonuçların kapsamı")
para(y,"Ölçümler bir Windows bilgisayarındaki bağımsız süreçlere ve sabit, dengeli ders örneklemine aittir. Nadir saldırı türleri için ayrı duyarlılık ve kurumlar arası gerçek ağ gecikmesi bu tasarımda ölçülmedi.")

y=page(2,"Deney tasarımı","Verinin ve modelin izlediği yol")
y=head(y,"Hazırlama ve istemci payları")
y=para(y,"39 sütun yapılandırmadaki sırayla alındı. Her sütuna eğitim bölümünden sağlanan ortalama ve ölçekle z-skoru uygulandı. Dört yerel dosya yalnızca eğitim satırlarını içerir. Tabloda hücreler normal / saldırı kayıt sayılarını gösterir.")
y=table(y-4,["Paylaşım","İstemci 1","İstemci 2","İstemci 3","İstemci 4"],[["IID"]+["5.000 / 5.000"]*4,["Non-IID","2.000 / 8.000","4.000 / 6.000","6.000 / 4.000","8.000 / 2.000"]],[83,105,105,105,104],10)
y=head(y,"Bir eğitim turu")
y=para(y,"Koordinatör aynı ağırlıkları dört TCP bağlantısına yollar. Her istemci 10.000 yerel kaydı karıştırır, bir epoch eğitir ve örnek sayısı, ortalama kayıp ve ağırlıklarını geri yollar. Koordinatör dört sonucu bekler, modeli birleştirir ve doğrulama kümesinde ölçer. Son turdan sonra sabit test kümesi açılır.")
y=para(y,"MLP’nin katmanları 39 → 64 → 32 → 1 boyutundadır. İki gizli katmanda ReLU, çıkışta tek logit vardır. Logit ≥ 0 saldırı kararıdır. NumPy uygulaması BCEWithLogitsLoss eşdeğerini logaddexp ile hesaplar. Adam için öğrenme oranı 0,001, batch 128, β₁ = 0,9, β₂ = 0,999 ve ε = 10⁻⁸ kullanıldı.")
y=para(y,"E1’de Adam durumu 10 epoch boyunca korunur. Federe koşularda her yerel epoch yeni Adam durumuyla başlar. Flower 1.44.0, FedAvg ağırlıklarını örnek sayısıyla hesaplar. Taşıma, uzunluk ön ekli ikili çerçeveler kullanan projeye özgü soket katmanıdır. [3]")
y=head(y,"Güven ve gizlilik varsayımları")
y=para(y,"Koordinatör, ilk veri hazırlama işlemi, sertifika kökü ve istemci açık anahtar kaydı güvenilirdir. Bir yetkili kurum kendi etiketlerini değiştirebilir. Laboratuvardaki süreçler aynı işletim sistemi hesabını paylaşır. Dosya düzeyinde kurum izolasyonu gerçek dağıtımda ayrıca kurulmalıdır.")
para(y,"Gerçek kurumlar yalnızca eğitime ait sayım, toplam ve kare toplamlarını güvenli toplulaştırma ile birleştirerek ortak ortalama ve varyans hesaplayabilir. Küçük gruplara ait açık istatistikler dağılım bilgisi sızdırabilir. Test kayıtlarını ölçeğe katmak ise değerlendirmeye bilgi sızdırır.")

y=page(3,"Test performansı","Temiz, bozuk ve savunmalı modeller")
y=para(y,"Tüm değerler yüzde cinsindendir. E1 ve E2 tek koşudur. Diğer satırlar 42, 43 ve 44 tohumlarının ortalaması ± örnek standart sapmasıdır. E5 ve E6 yanında verilen oran, birinci istemcinin saldırı etiketleri içindeki paydır.")
metrics=["accuracy","precision","recall","f1","fpr"]
y=table(y-5,["Deney","Accuracy","Precision","Attack Recall","F1","FPR"],[[name(k)]+[avg_sd(values(k,m)) for m in metrics] for k in groups],[70,86,86,94,84,82],9.5,25)
y=head(y,"Ölçütlerin okunması")
y=para(y,"Recall = TP / (TP + FN), kaçan saldırılara duyarlıdır. FPR = FP / (FP + TN), normal kayıtlarda yanlış alarm oranıdır. Precision = TP / (TP + FP), alarm verilen kayıtların ne kadarının saldırı olduğunu gösterir. F1, precision ve recall’un harmonik ortalamasıdır. Accuracy tüm doğru kararların payıdır.")
y=head(y,"Merkezi eğitim ve sınıf dengesizliği")
para(y,"42 tohumunda merkezi model 44 saldırıyı, temiz federe model 45 saldırıyı kaçırdı. Federe modelde yanlış alarm sekizden ikiye indi. E4’te istemcilerin sınıf oranlarını değiştirmek ortalama recall’u bu hassasiyette değiştirmedi. Bu karşılaştırma yalnızca sınıf oranı farklılığını sınar.")

y=page(4,"Hata dağılımı","Karışıklık matrisleri")
y=para(y,"Her matris 42 tohumuna ve aynı 5.000 test kaydına aittir. Satırlar gerçek, sütunlar tahmin edilen sınıftır. N normal, S saldırı anlamına gelir. Diğer tohumların tam hücre sayıları test.csv içindedir.")
for idx,k in enumerate(groups):
    col=idx%3
    row=idx//3
    x=46+col*171
    yy=y-row*128
    label(x,yy,name(k),13,True,teal)
    label(x+46,yy-18,"Tahmin N     Tahmin S",10)
    r=groups[k][0]["test"]
    for a,items in enumerate([("N","tn","fp"),("S","fn","tp")]):
        gy=yy-42-a*24
        label(x,gy,"Gerçek "+items[0],9)
        for b,field in enumerate(items[1:]):
            ink("#d7ece9" if a==b else "#f2e9e2")
            c.rect(x+45+48*b,gy-6,46,23,fill=1,stroke=0)
            num(x+83+48*b,gy,r[field],11)
para(118,"E5 %100’de yanlış alarm sıfıra inerken kaçan saldırı sayısı 49’a yükseldi. E6 %100’de iki yanlış alarma karşı 46 saldırı kaçtı. Bu iki hata türünün maliyeti gerçek bir izleme sisteminde ayrı değerlendirilmelidir.")

y=page(5,"Öğrenme dinamiği","On tur boyunca doğrulama kaybı")
y=para(y,"Yatay eksen 1–10. federe turu veya merkezi epoch’u, dikey eksen doğrulama BCE kaybını gösterir. Paneller aynı düşey ölçeği kullanır. Mavi çizgi 42, turuncu 43, yeşil 44 tohumudur. Eğitim kayıpları ve tur başına beş ölçüt turlar.csv içindedir.")
upper=max(h["loss"] for r in runs for h in r["history"])*1.08
for idx,(key,items) in enumerate(groups.items()):
    x=47+(idx%3)*171
    yy=y-(idx//3)*126
    label(x,yy,name(key),12,True)
    a,b=x+29,yy-82
    width,height=112,59
    c.setStrokeColor(HexColor("#b7c9ce"))
    c.line(a,b,a+width,b)
    c.line(a,b,a,b+height)
    label(x,b-2,"0",8)
    label(x,b+height-2,fmt(upper),8)
    label(a,b-13,"1",8)
    num(a+width,b-13,"10",8)
    for j,r in enumerate(items):
        pts=[(a+i*width/9,b+h["loss"]*height/upper) for i,h in enumerate(r["history"])]
        c.setStrokeColor(HexColor(["#27638a","#c27825","#13806a"][j]))
        c.setLineWidth(1.3)
        for p,q in zip(pts,pts[1:]): c.line(*p,*q)
para(116,"Etiket bozulması, özellikle %100 koşulunda, sabit sınıf eşiğindeki küçük recall farkından daha belirgin bir biçimde doğrulama kaybına yansır. Logit kaybı, modelin doğru sınıfa verdiği güveni de hesaba katar.")

y=page(6,"Savunma maliyeti","Etiket bozulmasının karşılaştırmalı etkisi")
y=para(y,"IID’de istemci 1’in 5.000 saldırı kaydından sırasıyla 1.500, 3.000 veya 5.000 etiket yalnızca yerel eğitim kopyasında değiştirildi. Aynı tohumda oranlar iç içe örnek kümelerini kullanır. Diğer üç kurumun etiketleri sabittir.")
y=head(y,"Aynı tohumdaki temiz FedAvg’ye göre fark")
rows=[]
for k in [("E5",.3),("E5",.6),("E5",1),("E6",0),("E6",.3),("E6",.6),("E6",1)]:
    rows.append([name(k)]+[avg_sd([a-b for a,b in zip(values(k,m),values(("E3",0),m))]) for m in ["recall","fpr","f1"]]+[fmt(st.mean(v["seconds"] for v in groups[k]),3)])
y=table(y-6,["Deney","Δ Recall (yp)","Δ FPR (yp)","Δ F1 (yp)","Süre (sn)"],rows,[77,109,111,110,95],10,24)
y=para(y,"yp yüzde puandır. E3 recall standart sapması "+fmt(st.stdev(values(("E3",0),"recall")),3)+" yp’dir. E5’te ortalama düşüş 0,08–0,12 yp olup bu saçılımı aşar. Üç eşleşmenin tamamında recall düşmüştür. %30’dan %60’a geçiş ortalama recall’u ayrıca düşürmedi. Üç tohum ve tek test örneklemi genellenebilir bir anlamlılık iddiası için sınırlıdır.")
y=head(y,"Medyan neyi geri kazandırdı?")
y=para(y,"Dört yerel ağırlığın her koordinatı sıralanır ve ortadaki ikisi ortalanır. Tek uç değerin etkisi azalır. Aynı başlangıç modeli, dört modeldeki koordinatları eşleştirir. Bir kurum ortadaki değerlere yakın bir güncelleme gönderebilir. Meşru ama farklı kurumların bilgisi de zayıflayabilir.")
e3=st.mean(v["seconds"] for v in groups["E3",0])
e6=st.mean(v["seconds"] for v in groups["E6",0])
para(y,f"Temiz medyanda ortalama F1, FedAvg’ye göre 0,013 yp daha düşüktür. Temiz FedAvg ortalama {fmt(e3,3)} sn, medyan {fmt(e6,3)} sn sürdü. Süreler bölümleme, süreç başlatma, eğitim ve doğrulamayı kapsar. Son test ve diske yazma hariçtir. Tek makinede kısa koşuların süre farkı işletim sistemi yüküne duyarlıdır.")

y=page(7,"Ağ kanıtı","Sokette görülen uygulama ve TLS kayıtları")
y=para(y,"42 tohumunda istemci 1 ile koordinatör arasına yalnızca 127.0.0.1 üzerinde bir TCP aktarıcı yerleştirildi. İki yöndeki gerçek baytlar TLS sonlandırılmadan kaydedildi. Her okuma için zaman, yön, uzunluk ve akış ofseti index.json dosyasındadır.")
ag=OUT/"ag"
rr=[]
for mode in ("E2","E3"):
    f=ag/mode
    index=json.loads((f/"index.json").read_text())
    rr.append([mode,str(index["front"]),str(index["server"]),str((f/"up.bin").stat().st_size),str((f/"down.bin").stat().st_size)])
y=table(y-6,["Koşu","Aktarıcı portu","Sunucu portu","İstemci → sunucu (B)","Sunucu → istemci (B)"],rr,[53,90,90,133,136],10)
y=head(y,"Şifresiz yük nasıl çözüldü?")
y=para(y,"E2 gönderim akışında 69. baytta ilk yerel model çerçevesi başlar. Dört baytlık uzunluk, 18.708 baytlık yükü tanımlar. Ağ bayt sırasındaki örnek sayısı 10.000 ve ilk yerel kayıp 0,164138 olarak çözülür. MLP1 imzasından sonra 4.673 adet little-endian float32 ağırlık okunabilir. İkili kodlama tek başına gizlilik sağlamaz.")
y=head(y,"TLS kaydı nasıl doğrulandı?")
y=para(y,"E3’te ilk istemci ve sunucu el sıkışma mesajları ClientHello ve ServerHello olarak ayrıştırıldı. Uç noktalar TLSv1.3 ve TLS_AES_256_GCM_SHA384 bildirdi. Ardından dış türü 23 olan korumalı kayıtlar görüldü. TLS 1.3, el sıkışmasının bir bölümünü de aynı dış türle sarar. Tek başına bu türden iç mesaj türü çıkarılamaz. [4]")
y=para(y,"İstemci güvenilen ders CA’sını ve localhost adını denetler. Farklı CA kullanıldığında sertifika zinciri doğrulanamadı. TLS aktarım sırasında dinlemeye ve değişikliğe karşı koruma sağlar. Uçların adresi, trafik hacmi ve zamanlaması gözlenebilir.")
y=head(y,"Hacim ve kayıt biçimi")
para(y,"Dört istemci ve on tur için koordinatör 748.000 bayt model çerçevesi gönderdi, 748.480 bayt aldı. Sayaç kimlik kanıtı ve TLS ek yükünü dışarıda bırakır. Üstteki tek istemci tablosu bunları içerir. PCAPNG dosyaları gerçek akıştan ayrıştırılmış Wireshark Upper PDU kayıtlarıdır. TCP segment sınırları, IP başlıkları ve yeniden iletimler ölçülmedi.")

y=page(8,"Kimlik ve kaynakça","Bağlantı kararları ve yeniden üretim")
y=para(y,"Sunucu her bağlantı için rastgele 32 baytlık bir sınama üretir. İstemci bağlam önekini, sınamayı ve kimliğini Ed25519 ile imzalar. Sunucu iddia edilen kimliğin kayıtlı açık anahtarıyla imzayı doğrular. Kararlar gerçek TLS oturumlarında iki uçtan kimlik.json dosyasına yazıldı.")
y=table(y-4,["Deneme","İstemci çıktısı","Sunucu çıktısı"],[
["Kayıtlı 1, 2, 3, 4 (dört oturum)","OK × 4","OK × 4"],["Kayıtsız 5","DENIED_UNREGISTERED","DENIED_UNREGISTERED"],
["1 adına 2’nin anahtarı","DENIED_SIGNATURE","DENIED_SIGNATURE"],["Kaydı kaldırılan 4","DENIED_UNREGISTERED","DENIED_UNREGISTERED"],
["Güvenilmeyen sunucu CA’sı","CERTIFICATE_VERIFY_FAILED","TLSV1_ALERT_UNKNOWN_CA"]],[172,164,166],9.5,23)
y=para(y,"TLS sunucunun kimliğini ve kanalın bütünlüğünü doğrular. İmza ve kayıt listesi eğitime kimlerin katılacağını belirler. Yetkili istemci 1 geçerli anahtarıyla yanlış etiketlerden öğrenilmiş ağırlıklar gönderebildi. Bu nedenle kimlik kararı ile güncellemenin kalitesi ayrı ölçüldü.")
y=head(y,"Anahtarlar, ortam ve sınırlar")
y=para(y,"Kök imza anahtarı yalnızca bellekte kullanılır. Sunucu ve istemci özel anahtarları çalıştırma süresince kullanıcının geçici dizinindedir. Açık anahtar listesi koordinatör belleğinde oluşturulur, ağdan kayıt kabul edilmez. Geçici dizin kapanışta temizlenir. Aynı kullanıcı hesabının ele geçirilmesi bu laboratuvarın tehdit modeli dışındadır.")
env=json.loads((OUT/"ortam.json").read_text())
y=para(y,f"Ortam: {env['os']}, {env['cores']} mantıksal işlemci, {env['cpu']}. Python {env['python']}, NumPy {env['packages']['numpy']}, Flower {env['packages']['flwr']}. Başlangıç ve tur sonu modelleri sonuç klasöründedir. Kurulum ve yeniden çalıştırma adımları README.md içindedir.",size=10.5)
y=head(y,"Kaynaklar ve yapay zekâ kullanımı")
for txt,url in [("[1] Ders veri paketi v1.0 ve öğrenci ödev föyü (2026).",None),
("[2] Canadian Institute for Cybersecurity. CIC IoT Dataset 2023.","https://www.unb.ca/cic/datasets/iotdataset-2023.html"),
("[3] McMahan ve ark. Communication-Efficient Learning, AISTATS (2017).","https://proceedings.mlr.press/v54/mcmahan17a.html"),
("[4] Rescorla. The Transport Layer Security (TLS) Protocol Version 1.3, RFC 8446.","https://www.rfc-editor.org/rfc/rfc8446")]:
    label(46,y,txt,10,False,teal if url else navy)
    if url: c.linkURL(url,(46,y-2,46+pdfmetrics.stringWidth(txt,"Body",10),y+10))
    y-=15
para(y-4,"Codex; kaynak kodunu, deney düzenini ve raporu hazırlamak, koşuları yürütmek ve kayıtları doğrulamak için kullanıldı. Sayısal tablolar kaydedilmiş koşu çıktılarından üretildi.",size=10)
c.save()

