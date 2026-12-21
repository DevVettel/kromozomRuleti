# Demo — Kontrol Listesi ve Video Senaryosu

Videonun hedef süresi 4 dakika (sınır 3–5 dk). Bölüm başlangıçları `SUBMISSION.json`'daki
`demo_timestamps` ile aynıdır; çekimden sonra gerçek sürelerle güncellenir.

## 1. Çekimden önce elle kontrol

Canlı URL'de, gizli pencerede yapılır.

**Canlı ortam**
- [ ] `/health` → `"status": "ok"`, `"database": "ok"` (bu istek uyuyan sunucuyu da uyandırır)
- [ ] `main`'deki son CI koşusu yeşil
- [ ] Eğitim amaçlı kullanım uyarısı sayfa kaydırılınca da görünüyor

**Ana akış**
- [ ] "Kistik fibrozis (AR)" örneği yükleniyor
- [ ] Analiz: AR mümkün ve "En olası", diğer beş model imkânsız
- [ ] AD kartındaki gerekçeye tıklayınca II-2 kırmızı, I-1 ve I-2 kesikli turuncu çerçeveleniyor
- [ ] Baba I-1, anne I-2 → oğul ve kız için etkilenme %25, taşıyıcılık %50
- [ ] Rulet, seed `12` → etkilenmiş bir kız (`DD`); 100 çocukta 29 etkilenmiş; tekrarında aynı sonuç
- [ ] Kaydet → bağlantıyı kopyala → başka tarayıcıda aynı soyağacı açılıyor
- [ ] SVG ve PNG iniyor

**Klavye** (fareye dokunmadan)
- [ ] `Tab` ile bireylere ulaşılıyor, odak çerçevesi görünüyor, `Enter` ya da boşluk seçiyor
- [ ] Birey silinince odak "Soyağacı" başlığında kalıyor
- [ ] Odaklanan öğe üstteki uyarının altında kalmıyor

**Telefon**
- [ ] Sayfa yana kaymıyor (geniş soyağacı ve grafik kendi kutusunda kayar)
- [ ] Yakınsama grafiğinin yazıları okunuyor

> Seed `42`'yi kullanma: bu örnekte 100 çocukta 42 etkilenmiş çıkıyor. Hata değil, nadir bir
> çekiliş; ama %25'e yakınsamayı anlatmak için kötü örnek.

## 2. Çekim hazırlığı

- Sunucu 15 dakika istek almazsa uyur: kayda başlamadan hemen önce siteyi aç.
- Tarayıcı %125 yakınlaştırma, bildirimler kapalı. Ekranda `.env`, Neon ya da Render paneli olmasın.
- Sekmeler: canlı uygulama, `/health`, GitHub Actions, `docs/03_AI_WORKFLOW.md`.

## 3. Senaryo

| Süre | Ekranda | Anlatılacak |
| :--- | :--- | :--- |
| 00:00–00:15 | Canlı URL, adres çubuğu görünür; `/health` | Proje adı, ekip, tek cümlelik vaat. Eğitim amaçlıdır, tanı aracı değildir. |
| **00:15**–01:40 | Boş editör: kurucu erkek, eş, oğul, kız ekle; birinin fenotipini "Etkilenmiş" yap | Ürün turu: semboller (kare erkek, daire kadın, dolu etkilenmiş), otomatik yerleşim ve konum etiketleri. |
| | Kaydet, bağlantıyı gizli pencerede aç | Veriler PostgreSQL'de; bağlantıyla paylaşılıyor, isim saklanmıyor. |
| **01:40**–02:35 | Kistik fibrozis örneği → Analiz et → AD gerekçesine tıkla | Hata senaryosu: etkilenmemiş iki ebeveynin etkilenmiş çocuğu var, AD imkânsız. Uygulama yalnızca "hayır" demiyor, hangi bireyde neden kırıldığını gösteriyor. |
| 02:35–03:10 | Çocuk riski %25 → seed `12`, ruleti çevir → 100 çocuk | %25 "dört çocuktan biri" garantisi değildir; küçük ailede sapma büyük, sayı arttıkça oran yaklaşır. |
| **03:10**–03:35 | GitHub Actions'ta yeşil koşu, birleşmiş bir PR | Lint, tip kontrolü, testler, Docker imajı; yeşilse Render'a otomatik deploy. |
| 03:35–04:00 | `CLAUDE.md`, ardından `03_AI_WORKFLOW.md`'den bir vaka | YZ aracına verilen kurallar ve YZ'nin yaptığı gerçek bir hatanın nasıl yakalandığı. |

## 4. Çekimden sonra

- [ ] Süre 3–5 dakika arasında, ses anlaşılır
- [ ] Video "liste dışı" yüklendi, bağlantı gizli pencerede açılıyor
- [ ] `SUBMISSION.json`: `demo_video_url`, `demo_timestamps`, `ci_run_url` dolduruldu
