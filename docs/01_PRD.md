# Ürün Gereksinim Dokümanı (PRD) — Kromozom Ruleti

> **Kromozom Ruleti**: Soyağacından kalıtım modeli çıkarımı ve risk hesaplama aracı.
> Eğitim amaçlıdır; klinik tanı veya genetik danışmanlık yerine geçmez.

## Problem

Genetik ve hesaplamalı biyoloji derslerinde soyağacı (pedigree) analizi temel bir konudur:
bir ailede bir özelliğin nasıl aktarıldığına bakıp kalıtım modelini bulmak ve bireylerin
taşıyıcı ya da etkilenmiş olma olasılığını hesaplamak. Bugün bu iş üç şekilde yapılıyor ve
üçü de eksik kalıyor:

1. **Elle, kâğıt üzerinde.** Öğrenci her kalıtım modelini tek tek dener. Hata yapması
   kolaydır, ama asıl sorun yaptığı hatanın *nerede* olduğunu bilmemesidir. Cevap
   anahtarı yalnızca "AR" der, "neden AD olamaz"ı göstermez.
2. **Çizim araçları.** Soyağacı çizer ama analiz yapmaz.
3. **Profesyonel klinik/araştırma yazılımları.** Ücretli, karmaşık, bağlantı analizi gibi
   bir öğrencinin ihtiyacının çok ötesinde özellikler sunar; öğretici değildir.

Eksik olan şey, **neden** sorusunu cevaplayan bir araç: "Bu soyağacında X'e bağlı resesif
model imkânsız, çünkü 7 numaralı etkilenmiş kızın babası etkilenmemiş" diyen ve kalan
modeller arasında hangisinin ne kadar olası olduğunu **sayıyla** gösteren bir araç.

## Hedef Kitle

| Kullanıcı | İhtiyacı |
| :--- | :--- |
| **Biyoloji / genetik / tıp öğrencisi** (birincil) | Ödev ve sınav soyağaçlarını çözerken kendi akıl yürütmesini kontrol etmek, hatasının nerede olduğunu görmek. |
| **Ders veren öğretim elemanı / asistan** | Derste canlı örnek göstermek, soru hazırlarken soyağacının istediği cevabı verdiğini (ve başka bir modelle de açıklanamadığını) doğrulamak. |
| **Meraklı kullanıcı** | Kendi ailesindeki bir özelliğin (ör. renk körlüğü) nasıl aktarıldığını anlamak — eğitim amaçlı uyarıyla. |

## Kullanıcı Hikayeleri

**Soyağacı oluşturma**
- **US-01** — Bir öğrenci olarak, birey ekleyip cinsiyetini (erkek/kadın/bilinmiyor) ve
  durumunu (etkilenmiş/etkilenmemiş/bilinmiyor) seçmek istiyorum; böylece ders kitabındaki
  soyağacını uygulamaya aktarabilirim.
- **US-02** — Bir öğrenci olarak, iki bireyi eş olarak bağlayıp onlara çocuk eklemek
  istiyorum; böylece kuşakları kurabilirim.
- **US-03** — Bir öğrenci olarak, soyağacının standart sembollerle (kare/daire/eşkenar
  dörtgen, dolu/boş) otomatik ve düzgün kuşaklar halinde çizilmesini istiyorum; böylece
  çizimle uğraşmadan analize odaklanabilirim.
- **US-04** — Bir öğrenci olarak, hazır ders kitabı örneklerinden birini (ör. hemofili,
  kistik fibrozis, Huntington) tek tıkla yüklemek istiyorum; böylece aracı hemen deneyebilirim.

**Analiz**
- **US-05** — Bir öğrenci olarak, "Analiz et" dediğimde altı kalıtım modelinin (AD, AR, XLD,
  XLR, Y'ye bağlı, mitokondriyal) her biri için *mümkün / imkânsız* sonucunu görmek
  istiyorum.
- **US-06** — Bir öğrenci olarak, imkânsız bir model için **hangi bireyde hangi kuralın
  kırıldığını** Türkçe bir cümleyle görmek ve o bireyin çizimde vurgulanmasını istiyorum;
  böylece kendi hatamı anlayabilirim.
- **US-07** — Bir öğrenci olarak, mümkün olan modeller arasında hangisinin daha olası
  olduğunu yüzde olarak görmek istiyorum; böylece "ikisi de mümkün ama hangisi daha iyi
  açıklıyor?" sorusunu cevaplayabilirim.

**Risk hesaplama**
- **US-08** — Bir öğrenci olarak, bir bireyi seçip seçili model altında onun *etkilenmiş*
  ve *taşıyıcı* olma olasılığını görmek istiyorum.
- **US-09** — Bir öğrenci olarak, iki bireyi seçip "bunların bir sonraki çocuğu"nun
  (cinsiyete göre ayrı ayrı) etkilenme riskini görmek istiyorum.
- **US-10** — Bir öğretim elemanı olarak, hastalık alel frekansını ve penetransı
  değiştirip sonucun nasıl değiştiğini göstermek istiyorum.

**Ruleti çevir**
- **US-13** — Bir öğrenci olarak, iki ebeveyn seçip "Ruleti çevir" dediğimde hesaplanan
  olasılıklara göre rastgele bir çocuk (cinsiyet + genotip + fenotip) üretilmesini
  istiyorum; böylece "%25 risk"in tek bir çocukta ne anlama geldiğini hissedebilirim.
- **US-14** — Bir öğrenci olarak, ruleti 100 kez çevirip gözlenen etkilenme oranının teorik
  riske nasıl yaklaştığını grafikte görmek istiyorum; böylece olasılık ile tek bir sonuç
  arasındaki farkı anlayabilirim.

**Kaydetme ve paylaşma**
- **US-11** — Bir öğrenci olarak, soyağacımı kaydedip daha sonra açmak istiyorum.
- **US-12** — Bir öğretim elemanı olarak, soyağacını bir bağlantıyla paylaşmak ve
  soyağacını SVG/PNG olarak indirmek istiyorum; böylece slayda koyabilirim.

## MVP Kapsamı

4–5 haftada canlıya alınacak özellikler. **Öncelik sırası** hafta planını belirler.

| # | Özellik | Hikayeler | Öncelik |
| :-: | :--- | :--- | :-: |
| 1 | Genetik motor: 6 kalıtım modeli için kısıt yayılımı + gerekçeli ihlal raporu | US-05, US-06 | P0 |
| 2 | Genetik motor: tam sayımla olabilirlik, model sonsalı, birey riski | US-07, US-08 | P0 |
| 3 | REST API + `/health` + yapısal doğrulama (döngü, cinsiyet-rol uyumu) | — | P0 |
| 4 | SVG soyağacı editörü: birey/eş/çocuk ekleme, düzenleme, silme, otomatik kuşak yerleşimi | US-01–03 | P0 |
| 5 | Analiz paneli: model kartları, ihlal açıklamaları, ihlal eden bireyin vurgulanması | US-05–07 | P0 |
| 6 | Ders kitabı örnek kütüphanesi (en az 6 vaka, her model için en az bir) | US-04 | P1 |
| 7 | Varsayımsal çocuk riski (iki ebeveyn seç → oğul/kız riski) | US-09 | P1 |
| 8 | Kaydetme, listeleme, paylaşım bağlantısı (PostgreSQL) | US-11, US-12 | P1 |
| 9 | "Ruleti çevir": tek çocuk ve 100 çocuk simülasyonu, yakınsama grafiği | US-13, US-14 | P1 |
| 10 | Alel frekansı ve penetrans ayarı | US-10 | P2 |
| 11 | SVG/PNG dışa aktarma | US-12 | P2 |

**Kabul ölçütleri (demo senaryosu bunlara dayanır):**
- İki etkilenmemiş ebeveynin etkilenmiş çocuğu olan soyağacında AD → *imkânsız*, gerekçe
  o çocuğu ve ebeveynlerini işaret eder; AR → *mümkün* ve en olası modeldir.
- İki taşıyıcı (Aa × Aa) ebeveynin sonraki çocuğu için AR riski tam olarak **%25** çıkar.
- XLR altında etkilenmiş bir erkeğin kızının taşıyıcılık olasılığı **%100** çıkar.
- Kendi kendisinin atası olan bir birey içeren soyağacı `422` ile reddedilir.
- Aynı `seed` ile yapılan ruleti çevir isteği her zaman aynı çocukları üretir.
- Ebeveyn genotipleri soyağacından kesin çıkan bir ailede (ör. etkilenmiş çocuğu olan iki
  etkilenmemiş ebeveyn, AR → ikisi de `Dd`) 10.000 çocukluk simülasyonda gözlenen etkilenme
  oranı 0.25'ten en fazla ±0.02 sapar.
- 40 bireylik bir soyağacının analizi 2 saniyenin altında döner.

## Kapsam Dışı

Bu sürümde **bilinçli olarak** yapılmayacaklar:

- **Gerçek klinik kullanım.** Sonuçlar tanı veya danışmanlık yerine geçmez; arayüzde
  sabit uyarı bulunur.
- **Kişisel/sağlık verisi saklama.** İsim, kimlik no, doğum tarihi alanı yok; bireyler
  yalnızca etiket taşır.
- **Çok lokuslu ve karmaşık kalıtım**: poligenik özellikler, epistazi, genomik imprinting,
  bağlantı (linkage) analizi, LOD skoru.
- **Mitokondriyal heteroplazmi** ve yaşa bağlı penetrans (MT tam aktarım varsayılır,
  penetrans tek bir sabit sayıdır).
- **Akraba evliliği döngülerinin çizimi.** Motor döngülü soyağacını hesaplayabilir, ancak
  editör MVP'de döngülü yerleşimi düzgün çizmeyi garanti etmez.
- **Kullanıcı hesapları ve giriş.** Paylaşım tahmin edilemez bağlantı (slug) ile yapılır.
- GEDCOM / PED dosyası içe-dışa aktarma, mobil uygulama, çoklu dil.
