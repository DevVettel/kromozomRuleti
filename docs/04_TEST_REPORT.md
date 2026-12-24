# Test ve Kalite Güvencesi Raporu — Kromozom Ruleti

## Test Stratejisi

Test piramidinin ağırlığı **genetik motordadır**, çünkü ürünün doğruluğu orada yaşar ve
`core/` saf Python olduğu için (bkz. ADR-01, `CLAUDE.md` §3) veritabanı ya da sunucu olmadan
milisaniyeler içinde test edilebilir.

| Katman | Araç | Konum | Neyi doğrular |
| :--- | :--- | :--- | :--- |
| Birim — motor | pytest | `tests/unit/` | Kısıt yayılımı, olabilirlik, sonsal, risk, rulet, yapısal doğrulama |
| Entegrasyon — API + DB | pytest + FastAPI TestClient + PostgreSQL | `tests/integration/` | Uç noktaların HTTP sözleşmesi, hata kodları, kalıcılık |
| Birim — frontend | Vitest | `src/frontend/src/**/*.test.ts` | Yerleşim algoritması, editör işlemleri, API istemcisi ve sözleşme, rulet çarkı, paylaşım bağlantısı, SVG dışa aktarma |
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
  farklı çift için çocuk riski HTTP üzerinden **2 sn** bütçesinin altında kalmalı.
  41. birey eklenince istek motor çalışmadan `422 invalid_pedigree` ile reddedilir.
  `error.details.issues[].code` alanında `too_many_individuals` döner.

**Uç durumlar (Faz 5, `tests/integration/test_edge_cases.py`):**
- Bütün fenotipler bilinmiyorsa altı model de tutarlıdır ve her birinin sonsalı önselde
  (1/6) kalır; eşitlikte `best_mode` sabit sıradaki ilk model (`AD`) olur. Çocuk riski ve
  rulet bu ailede de çalışır.
- Tek kişilik soyağacı (erkek/kadın, etkilenmiş/etkilenmemiş) `200` ile analiz edilir.
- Hiçbir modelin tutmadığı aile: analiz `200` ve `best_mode: null`, risk `average: null`,
  rulet `422 no_consistent_mode`.
- Eksik penetranslı (%80) 32 bireylik geniş aile `too_complex` vermeden çözülür. Bu test,
  dışarıdan evlenen kurucuların sıralamasındaki hatayı (YZ günlüğü, Vaka 6) geri gelirse yakalar.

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

Rapor, 21 Aralık 2026'da `main` dalının `a4f4b2d` commit'inde çalışan başarılı CI koşusuna
dayanır. PostgreSQL 16 ile backend kontrolleri, frontend lint, tip denetimi, Vitest ve üretim
derlemesi geçti. Docker imajı derlendi, `/health` ve kök sayfa yanıt verdi.
[CI koşusu #50893779328](https://github.com/DevVettel/kromozomRuleti/actions/runs/50893779328)

| Paket | Test sayısı | Geçen | Kapsam |
| :--- | :-: | :-: | :-: |
| `tests/unit` | 264 | 264 | `core/` %99 (yerelde, yalnızca birim testleriyle) |
| `tests/integration` | 114 | 114 | — |
| **Backend toplam** | **378** | **378** | **%98** (`app`, 1267 deyimden 20'si çalışmadı) |
| frontend (Vitest, 12 dosya) | 98 | 98 | ölçülmüyor |

Statik analiz: `ruff check` ve `ruff format --check` temiz; ESLint ve `tsc --noEmit` hatasız.
Pytest tek bir uyarı veriyor: Starlette'in `TestClient`'ı `httpx` ile kullanmayı
kullanımdan kaldırıyor (`StarletteDeprecationWarning`). Bu bir test bağımlılığı uyarısı,
uygulama kodunu etkilemiyor.

**Kapsam dışında kalan satırlar** (backend, CI koşusu):

| Dosya | Satır | Neden çalışmadı |
| :--- | :--- | :--- |
| `main.py` | 24–34 | `lifespan`: testler `TestClient`'ı bağlam yöneticisi olmadan kullandığı için açılışta tablo kurma ve kapanış yolu koşmuyor; tablolar test fikstüründe kuruluyor |
| `main.py` | 57–58 | Genel `500` işleyicisi; bilerek hata fırlatan bir uç yok |
| `db/session.py` | 70 | Bellek içi SQLite dalı: CI Postgres'e karşı koştuğu için çalışmıyor. Dosyalı SQLite dalını `test_database.py` CI'da da denetliyor |
| `core/roulette.py` | 147–148, 152 | CI vakalarında ortak ebeveyn dağılımı boş kalmadı ve sayım sınırı aşılmadı |
| `api/errors.py`, `core/constraints.py`, `core/likelihood.py`, `core/modes.py`, `core/risk.py` | birer satır | CI vakalarında tetiklenmeyen savunma dalları (ör. tanımsız HTTP hatası, geçersiz genotip) |

Ölçülen süreler (geliştirme makinesi, Apple Silicon): 40 bireylik dört kuşaklı ailenin
analizi ≈ 2 ms (AR için 442, XLR için 173 sayım durumu); eksik penetranslı 32 bireylik geniş
ailede ≈ 31 ms (en çok AD, ≈ 11.500 durum). İki de `MAX_STATES` (200.000) sınırının çok altında.

**Elle doğrulama (24 Aralık 2026, yerel sunucu, Chromium).** Üretim derlemesi FastAPI'den
sunularak kistik fibrozis örneği denendi. AR tek mümkün model çıktı. AD gerekçesine tıklayınca
II-2, I-1 ve I-2 çizimde vurgulandı. Çocuk riski %25, taşıyıcılık %50 göründü. Seed `12` ile
100 çocuğun 29'u etkilendi. SVG ve PNG indi, paylaşım bağlantısı ayrı bir tarayıcı oturumunda
aynı soyağacını açtı. 320 ve 390 piksel genişlikte sayfa yana kaymadı, konsolda hata görülmedi.

## Bilinen Kısıtlar

- **Üstel en kötü durum.** İstek, varsayılan 40 birey sınırını aştığında motor çalışmadan
  `422 invalid_pedigree` döner. Sınırın içindeki soyağaçlarında da tam sayım üstel büyüyebilir.
  Sayım `MAX_STATES` sınırını aşarsa ilgili model analiz ve risk yanıtında `too_complex`
  olur. Test edilen 40 bireylik ve eksik penetranslı 32 bireylik örnekler bu sınırın altında kaldı.
- **Model varsayımları test kapsamını sınırlar.** De novo mutasyon, heteroplazmi, yaşa bağlı
  penetrans modellenmediği için bu durumlar test edilmez (PRD → Kapsam Dışı).
- **Canlı ortam henüz doğrulanmadı.** Render + Neon deploy'u (#7) tamamlanana kadar `/health`
  yalnızca CI'daki Docker konteynerinde ve yerelde denetleniyor.
- **Arayüz uçtan uca (E2E) testi yok.** Editör etkileşimleri (sürükleme, seçme) otomatik test
  edilmiyor; yerleşim algoritması saf fonksiyon olarak test ediliyor, etkileşim demo
  öncesi elle kontrol listesiyle doğrulanıyor.
