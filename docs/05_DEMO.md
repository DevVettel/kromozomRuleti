# Kromozom Ruleti demosu

**Süre** 03:50 · **Görüntü** 1920 × 1080, 25 kare/sn · **Dil** Türkçe

Kayıt, ayrı bir Chromium penceresinde [canlı uygulamada](https://kromozom-ruleti.onrender.com/)
alındı. Adres çubuğu ilk kareden itibaren görünür. Kayıtta kişisel masaüstü, gerçek aile
bilgisi veya yönetim paneli yoktur. Seslendirmede Sound ile üretilen bir anlatıcı kullanıldı.
Türkçe altyazılar MP4 içinde seçilebilir ve ayrı SRT olarak da saklanır.

## Bölümler

| Başlangıç | Görüntü ve işlem |
| --- | --- |
| 00:00 | Canlı adres, projenin amacı ve [sağlık yanıtı](https://kromozom-ruleti.onrender.com/health) |
| **00:15** | Soyağacı editöründe kurucu, eş, oğul ve kız ekleme. Kızın fenotipini değiştirme |
| 00:55 | Kurgusal aileyi kaydetme, bağlantıyı kopyalama ve kaydı yeniden açma |
| **01:15** | Kistik fibrozis örneğini yükleme ve altı kalıtım modelini karşılaştırma |
| 01:35 | Otozomal dominant modelin elenme gerekçesi. II-2 ve ebeveynlerini çizimde gösterme |
| 01:55 | Otozomal resesif modelin ağırlığını sonraki çocuğun riskinden ayırma |
| 02:15 | I-1 ve I-2 için çocuk riski. Etkilenme %25, taşıyıcılık %50 |
| 02:35 | Rulet ve yakınsama grafiği. Başlangıç değeri 12 ile 100 çocukta 29 etkilenmiş |
| **02:55** | [GitHub Actions](https://github.com/DevVettel/kromozomRuleti/actions/runs/50893779328) üzerinde üç başarılı iş |
| 03:15 | Kaynak dizini, proje kuralları ve yerel Codex CLI çıktısı |
| 03:35 | YZ günlüğündeki üçüncü vaka ve hatalı örneğin tekrarlanmasını önleyen test |

Kalın yazılan üç başlangıç, `SUBMISSION.json` içindeki bölüm zamanlarıdır.
Videodaki 378 backend testi, kayıtta gösterilen `a4f4b2d` sürümüne aittir.
Son yerel test sonuçları [test raporunda](04_TEST_REPORT.md) yer alır.

## Tekrar denemek için

- [x] Uygulamanın adresi ve sağlık kontrolü oturum açılmadan çalışıyor.
- [x] AR kartı tek mümkün modeli gösteriyor. Diğer beş kart gerekçe sunuyor.
- [x] AD gerekçesi birincil bireyi kırmızı, ebeveynleri turuncu kesikli çizgiyle vurguluyor.
- [x] Tohum değeri 12 ile ilk sonuç etkilenmiş bir kız. Tekrarlanan yüzlü çekiliş 29/100.
- [x] Kaydedilen aile başka bir oturumda açıldı. Kayıt sonunda yalnızca geçici demo ailesi
      silindi. Videodaki örnek paylaşım bağlantısı bu nedenle artık çalışmaz.
- [x] SVG ve PNG dışa aktarma, klavyeyle seçim ve silme sonrası odak kontrol edildi.
- [x] 320 ve 390 piksel genişlikte sayfa yana taşmıyor. Grafik kendi alanında kaydırılabiliyor.
- [x] MP4 görüntü ve ses akışları 230 saniye. Dosya baştan sona çözümlendi.
- [ ] YouTube bağlantısı dışarıdan erişilebilir durumda. Bu adım yerel teslimden sonra yapılır.
