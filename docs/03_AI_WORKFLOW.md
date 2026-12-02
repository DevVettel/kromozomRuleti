# Yapay Zeka Kullanım ve Hata Günlüğü — Kromozom Ruleti

> Bu dosya proje boyunca **canlı** tutulur. YZ'nin kayda değer bir hızlandırma sağladığı ya da
> hata yaptığı her durumda, o PR içinde buraya bir kayıt eklenir (bkz. `CLAUDE.md` → "Bitti" tanımı).

## Kullanılan YZ Araçları

| Araç | Kim kullandı | Ne için |
| :--- | :--- | :--- |
| Claude Code (CLI) | Ekip | Proje fikri, PRD/mimari dokümanları, `CLAUDE.md` kural dosyası, iskelet |
| _(eklenecek: Cursor / Copilot vb.)_ | | |

**Bağlam yönetimi:** Tüm araçlar kökteki `CLAUDE.md` dosyasını proje sözleşmesi olarak okur
(`AGENTS.md` aynı dosyaya yönlendirir). Kurallar tek yerde tutulduğu için araç değiştirildiğinde
davranış değişmez. Mimari kararlar `docs/02_ARCHITECTURE.md` içindeki ADR'lerde, YZ'nin
"neden böyle yapılmış?" sorusuna cevap bulacağı yerde durur.

## Başarılı Prompt Örnekleri

### 1. Proje fikri ve kapsamın daraltılması
- **Prompt (özet):** Ödev metni (notebook) verildi; "projeyi anla, fikir bul, iki kişi yapacağız,
  klon olmasın, farklı ama iyi bir şey istiyorum."
- **Süreç:** İlk tur öneriler (sekans sürüm kontrolü, varyant raporu, klonlama planlayıcı) iki kişi
  ve 4–5 hafta için fazla iddialı bulundu; "daha basit" geri bildirimiyle ikinci tur üç fikir
  üretildi. Her fikir, rubrikteki "hata/çakışma senaryosu" şartına doğal olarak uyup uymadığına
  göre değerlendirildi. Ödev örneğine (LabTrack, slot çakışması) mantıkça benzeyen fikir
  bilinçli olarak elendi.
- **Sonuç:** Kalıtım modeli çıkarımı seçildi; hata senaryosu uydurma bir validasyon değil,
  genetiğin kendi kuralı ("iki etkilenmemiş ebeveynden dominant etkilenmiş çocuk olmaz").

### 2. _(geliştirme sırasında eklenecek)_

### 3. _(geliştirme sırasında eklenecek)_

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1 — Dokümanlar arası sözleşme tutarsızlığı
- **Ne oldu:** YZ, `CLAUDE.md`'de imkânsız modelin `consistent: false` alanıyla döneceğini yazdı;
  aynı oturumda yazdığı `02_ARCHITECTURE.md`'deki örnek yanıt ise `status: "inconsistent"`
  kullanıyordu.
- **Neden önemli:** Kural dosyası YZ'nin kod yazarken okuduğu kaynak. Tutarsızlık kalsaydı
  backend bir alanı, frontend diğerini bekleyebilirdi; hata ancak entegrasyonda ortaya çıkardı.
- **Tespit ve düzeltme:** Dokümanlar repoya girmeden önce yapılan çapraz okumada fark edildi;
  `status` biçimi (üç değerli: `consistent` / `inconsistent` / `too_complex`) tek doğru kabul
  edildi ve `CLAUDE.md` buna göre düzeltildi.

### Vaka 2 — İstatistiksel olarak yanlış kabul ölçütü
- **Ne oldu:** "Ruleti çevir" özelliği eklenirken PRD'ye "10.000 çocukluk simülasyonda gözlenen
  oran teorik riske ±0.02 yakınsar" ölçütü yazıldı. Oysa mimaride (doğru biçimde) kardeşlerin
  aynı ebeveyn genotiplerini paylaştığı tasarlanmıştı. Ebeveyn genotipi belirsizse
  (ör. `DD` veya `Dd` olabilir) simülasyon, ortalama riske değil, çekilen ebeveyn
  genotipinin riskine yakınsar. Ölçüt, doğru çalışan bir kodu "hatalı" ilan ederdi.
- **Tespit ve düzeltme:** PRD ile mimari bölümün karşılaştırılmasıyla fark edildi. Ölçüt,
  ebeveyn genotiplerinin soyağacından kesin çıktığı bir aileyle sınırlandırıldı
  (etkilenmiş çocuklu iki etkilenmemiş ebeveyn, AR → ikisi de `Dd` → oran 0.25).
- **Ders:** Olasılıksal bir özelliğin kabul ölçütü yazılırken "neye koşullu?" sorusu açıkça sorulmalı.
