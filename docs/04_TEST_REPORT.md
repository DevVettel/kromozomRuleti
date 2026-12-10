# Test ve Kalite Güvencesi Raporu — Kromozom Ruleti

> Proje ilerledikçe güncellenir. "Test Sonuçları" bölümü teslimden önce son yeşil CI
> koşusundan doldurulur.

## Test Stratejisi

Test piramidinin ağırlığı **genetik motordadır**, çünkü ürünün doğruluğu orada yaşar ve
`core/` saf Python olduğu için (bkz. ADR-01, `CLAUDE.md` §3) veritabanı ya da sunucu olmadan
milisaniyeler içinde test edilebilir.

| Katman | Araç | Konum | Neyi doğrular |
| :--- | :--- | :--- | :--- |
| Birim — motor | pytest | `tests/unit/` | Kısıt yayılımı, olabilirlik, sonsal, risk, rulet, yapısal doğrulama |
| Entegrasyon — API + DB | pytest + FastAPI TestClient + PostgreSQL | `tests/integration/` | Uç noktaların HTTP sözleşmesi, hata kodları, kalıcılık |
| Birim — frontend | Vitest | `src/frontend/src/**/*.test.ts` | Soyağacı yerleşim algoritması, API tipleri |
| Statik analiz | Ruff, ESLint, `tsc --noEmit` | CI | Stil, olası hatalar, tip güvenliği |

**Motor testlerinin dört türü:**

1. **Ders kitabı vakaları (altın testler).** Cevabı bilinen klasik soyağaçları
   (`core/samples.py`) beklenen sonuçlarla karşılaştırılır:
   - Etkilenmiş çocuklu iki etkilenmemiş ebeveyn → AD *imkânsız*, AR *mümkün ve en olası*.
   - `Dd × Dd` ebeveynlerin sonraki çocuğu → AR riski **1/4**.
   - XLR: etkilenmiş erkeğin kızı → taşıyıcılık olasılığı **1**; oğlu → etkilenme olasılığı **q**'ya bağlı ve babadan bağımsız.
   - XLD: etkilenmiş babanın tüm kızları etkilenmiş olmalı; etkilenmemiş kız → XLD *imkânsız*.
   - YL: etkilenmiş kadın → YL *imkânsız*.
   - MT: etkilenmiş babanın etkilenmiş çocuğu, anne etkilenmemişse → MT *imkânsız*.
2. **Gerekçe testleri.** İmkânsız bulunan her model için `violations[]` içindeki bireyin ve
   kuralın doğru olduğu doğrulanır; yalnızca "imkânsız" demek yetmez, *doğru kişiyi* göstermelidir.
3. **Değişmez (invariant) testleri.** Her tutarlı model ve her birey için genotip marjinallerinin
   toplamı 1; tutarlı modellerin sonsal toplamı 1; tüm olasılıklar `[0, 1]` içinde.
   Kısıt yayılımı tek başına sayımla karşılaştırılır: küçük soyağaçlarında, budanmamış kaba
   kuvvet sayımın sıfır olasılık verdiği her genotip kısıt yayılımıyla da elenmiş olmalıdır
   (çapraz doğrulama).
4. **Rulet testleri.** Aynı `seed` → aynı çocuklar; kesin genotipli ailede 10.000 çocukta
   gözlenen oran teorik değerden en fazla ±0.02 sapar.

**Entegrasyon testlerinin kapsamı:** Her uç nokta için en az bir başarılı, en az bir hata durumu
(`CLAUDE.md` §5). Özellikle:
- Yapısal hata (döngü, kendi kendinin atası, erkek birey anne olarak) → `422` ve doğru `error.code`.
- Genetik tutarsızlık → `200` ve `status: "inconsistent"` (ADR-05'in sözleşmesi).
- Kaydet → getir → güncelle → sil → `404` döngüsü.
- `/health` → `200`; veritabanı erişilemezken → `503`.

**Uçtan uca ve performans (Faz 3):**
- `tests/integration/test_end_to_end.py` her ders kitabı örneğini frontend'in izleyeceği yoldan
  geçirir: `GET /api/samples/{id}` → `POST /api/analyze` → önerilen çift için `POST /api/risk`.
  Beklenen en olası model, elenen modeller ve sonraki çocuğun riski HTTP yanıtından denetlenir;
  sonsal ve genotip toplamlarının 1 olduğu değişmezi her bireyde yeniden doğrulanır.
- Her yapısal sorun türü (yinelenen anahtar, bilinmeyen ebeveyn, tek ebeveyn, kendi ebeveyni,
  cinsiyet-rol uyumsuzluğu, döngü) ayrı ayrı `422 invalid_pedigree` ve doğru `issues[].code` ile döner.
- Altı modelin hiçbirinin tutmadığı bir soyağacı bile `200` döner, `best_mode: null` olur.
- `tests/integration/test_performance.py`: 40 bireylik dört kuşaklı ailenin analizi ve iki
  farklı çift için çocuk riski HTTP üzerinden **2 sn** bütçesinin altında kalmalı. Geliştirme
  makinesinde (Apple Silicon) ölçülen: analiz ≈ 0.01 sn, çocuk riski ≈ 0.08–0.11 sn.
  41. birey eklenince istek motor çalışmadan `422 too_many_individuals` ile reddedilir.

## Çalıştırma Komutları

```bash
# Kurulum (Python 3.12)
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Tüm Python testleri
pytest

# Yalnızca motor (hızlı, DB gerektirmez)
pytest tests/unit

# Kapsam raporu
pytest --cov=app --cov-report=term-missing

# Lint ve format kontrolü
ruff check . && ruff format --check .

# Frontend
cd src/frontend && npm ci && npm run lint && npm run typecheck && npm test

# Her şey konteynerde
docker compose up --build
```

## Test Sonuçları

_Teslimden önce son yeşil CI koşusundan doldurulacak._

| Paket | Test sayısı | Geçen | Kapsam |
| :--- | :-: | :-: | :-: |
| `tests/unit` | — | — | — |
| `tests/integration` | — | — | — |
| frontend (Vitest) | — | — | — |

Son CI koşusu: _(link)_

## Bilinen Kısıtlar

- **Üstel en kötü durum.** Tam sayım, fenotipi bilinmeyen çok sayıda birey içeren büyük
  soyağaçlarında üstel büyüyebilir. `MAX_INDIVIDUALS = 40` ve `MAX_STATES` sınırları bunu
  `too_complex` sonucuna çevirir; bu sınırın davranışı test edilir ama "gerçekçi büyük aile"
  performansı ölçülmez.
- **Model varsayımları test kapsamını sınırlar.** De novo mutasyon, heteroplazmi, yaşa bağlı
  penetrans modellenmediği için bu durumlar test edilmez (PRD → Kapsam Dışı).
- **Arayüz uçtan uca (E2E) testi yok.** Editör etkileşimleri (sürükleme, seçme) otomatik test
  edilmiyor; yerleşim algoritması saf fonksiyon olarak test ediliyor, etkileşim demo
  öncesi elle kontrol listesiyle doğrulanıyor.
