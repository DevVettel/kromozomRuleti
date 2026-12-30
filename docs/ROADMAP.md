# Yol Haritası — Kromozom Ruleti

5 faz, her biri yaklaşık bir hafta. Hedef teslim: **6 Ocak 2027** (resmi tarih duyurulunca
güncellenecek). Her fazın bir **çıkış ölçütü** var; ölçüt sağlanmadan sonraki faza
geçilmez, eksik kalan iş bir sonraki fazın ilk işi olur.

Görevler GitHub'da aynı adlı **Milestone**'lar altında issue olarak takip edilir. Bu dosya
özet ve gerekçedir; güncel durum issue'larda.

| Faz | Tarih | Tema | Çıkış ölçütü |
| :-: | :--- | :--- | :--- |
| 1 | 2–8 Ara | Temel ve canlı iskelet | Canlı URL'de `/health` ve boş React sayfası; CI frontend dahil yeşil |
| 2 | 9–15 Ara | Genetik motor + soyağacı çizimi | Motor tüm ders kitabı testlerini geçiyor; editörde soyağacı çiziliyor |
| 3 | 16–22 Ara | API ve uçtan uca akış | **Canlıda demo akışı çalışıyor**: örnek yükle → analiz → gerekçe → risk |
| 4 | 23–29 Ara | Kalıcılık, rulet, cila | Kaydet/paylaş ve "Ruleti çevir" canlıda |
| 5 | 30 Ara–6 Oca | Kalite, doküman, teslim | Teslim kontrol listesinin tamamı işaretli, demo videosu çekildi |

**Planın üç ilkesi:**

1. **Canlıya ilk hafta çıkılır.** Render/Neon/Docker sorunları son haftada çıkarsa proje batar;
   boş bir sayfa bile olsa Faz 1'de canlıda olunur ve her birleştirmeden sonra yeniden deploy edilir.
2. **Kimse kimseyi beklemez.** Faz 2'de API yanıt modelleri ve örnek JSON yanıtlar erkenden
   sabitlenir. Emre, Faz 3'teki ekranları bu örneklerle sahte (mock) veri üzerinde kurar;
   API hazır olunca yalnızca veri kaynağı değişir.
3. **Demonun kalbi Faz 3 sonunda biter.** PRD'deki P0 özellikleri Faz 3'te tamamlanır. Faz 4'teki
   her şey üzerine eklenen artıdır; zaman daralırsa ilk kesilecek olanlar P2'lerdir.

Kişi A = Enes Öztürk (genetik motor, API, veritabanı) · Kişi B = Emre Alma (frontend, DevOps, CI/CD)

---

## Faz 1 — Temel ve canlı iskelet (2–8 Aralık)

**Amaç:** İki kişinin de bağımsız çalışabileceği zemin ve ilk canlı URL.

| Kim | Görev |
| :-: | :--- |
| A | ✅ Repo, dokümanlar, `CLAUDE.md`, CI, Docker, `/health` iskeleti |
| A | ✅ Soyağacı veri modelleri ve yapısal doğrulama (PR #2) |
| A | ✅ 6 kalıtım modelinin tanımı: genotip alfabesi, cinsiyete göre genotipler, aktarım, penetrans (`core/modes.py`) |
| B | ✅ Vite + React + TypeScript iskeleti; ESLint, Vitest, `typecheck` script'leri (`src/frontend`) |
| B | ✅ Multi-stage Dockerfile: frontend derlenip FastAPI'den statik sunuluyor (ADR-03) |
| B | ✅ Neon ve Render kurulumu, canlı sağlık kontrolü. Otomatik dağıtım ayarı `render.yaml` içinde. |

**Çıkış ölçütü:** `https://…onrender.com/health` → `200`, kök adres React sayfasını gösteriyor;
CI'daki frontend işi gerçekten lint/test çalıştırıyor.

## Faz 2 — Genetik motor + soyağacı çizimi (9–15 Aralık)

**Amaç:** Ürünün iki ağır parçası ayrı ayrı, birbirini beklemeden biter.

| Kim | Görev |
| :-: | :--- |
| A | ✅ Kısıt yayılımı + Türkçe gerekçeli ihlaller, 6 modelin hepsi (`core/constraints.py`) |
| A | ✅ Tam sayımla olabilirlik ve genotip marjinalleri, `MAX_STATES` koruması (`core/likelihood.py`) |
| A | ✅ Model sonsalı, birey riski, varsayımsal çocuk riski (`core/risk.py`) |
| A | ✅ Ders kitabı örnekleri: her model için en az bir vaka, bilinen cevaplarıyla altın testler (`core/samples.py`) |
| A | ✅ **API yanıt modellerini erken sabitle** ve örnek JSON yanıtları `tests/fixtures/` altında paylaş (Emre'nin mock'u için) |
| B | ✅ Soyağacı yerleşim algoritması: kuşak ataması, eşler yan yana, çocuklar ortalı; saf TS + Vitest (ADR-04) |
| B | ✅ SVG çizim: standart semboller (kare/daire/eşkenar dörtgen, dolu/boş), kuşak numaraları |
| B | ✅ Editör: birey ekle/düzenle/sil, eş ve çocuk ekleme, tek ebeveynde otomatik bilinmeyen eş |

**Çıkış ölçütü:** `pytest tests/unit` altın testlerin hepsini geçiyor (iki taşıyıcı → 1/4, vb.);
editörde ders kitabından bir soyağacı elle kurulup doğru çiziliyor.

## Faz 3 — API ve uçtan uca akış (16–22 Aralık)

**Amaç:** Demonun kalbi canlıda çalışır. Bu fazın sonunda proje, sonraki fazlar hiç
yapılmasa bile teslim edilebilir durumdadır.

| Kim | Görev |
| :-: | :--- |
| A | ✅ `POST /api/analyze`, `POST /api/risk`, `GET /api/samples`, ortak hata biçimi ve `422` eşlemesi |
| A | ✅ Her uç için entegrasyon testleri (başarılı + hata), performans testi: 40 birey < 2 sn |
| B | ✅ API istemcisi ve TypeScript tipleri (`status` alanı zorunlu, ADR-05) |
| B | ✅ Analiz paneli: 6 model kartı, sonsal yüzdeleri, ihlal gerekçeleri, ihlal eden bireyin çizimde vurgulanması |
| B | ✅ Risk paneli: birey seç → etkilenme/taşıyıcılık; iki ebeveyn seç → oğul/kız riski |
| B | ✅ Örnek kütüphanesinden tek tıkla yükleme; "sunucu uyanıyor" göstergesi (ADR-02); eğitim amaçlı kullanım uyarısı |

**Çıkış ölçütü:** Canlı URL'de: örnek soyağacı yükle → analiz et → "AD imkânsız" gerekçesi ve
vurgulanan birey → AR en olası → sonraki çocuk riski %25. Demo videosunun
`core_logic_and_error_case` bölümü bu akıştır.

## Faz 4 — Kalıcılık, rulet, cila (23–29 Aralık)

**Amaç:** P1 özellikler. Yılbaşı haftası olduğu için yük bilerek hafif tutuldu.

| Kim | Görev |
| :-: | :--- |
| A | ✅ Veritabanı katmanı: SQLAlchemy tabloları, `pedigrees` CRUD + paylaşım `slug`'ı, entegrasyon testleri (Postgres CI servisi) |
| A | ✅ `/health` veritabanı kontrolü (erişilemezse `503`), `analysis_runs` ile süre/boyut loglama |
| A | ✅ Rulet: `core/roulette.py` (seed'li, aile düzeyinde örnekleme) + `POST /api/roulette` |
| B | ✅ Kaydet, kayıtlı soyağacını aç, paylaşım bağlantısını kopyala |
| B | ✅ "Ruleti çevir" ekranı: tek çocuk animasyonu + 100 çocuk yakınsama grafiği |
| B | ✅ *(P2, zaman kalırsa)* Alel frekansı/penetrans ayarı, SVG/PNG dışa aktarma |

**Çıkış ölçütü:** Kaydedilen soyağacı paylaşım bağlantısıyla başka tarayıcıda açılıyor;
rulet canlıda çalışıyor ve aynı seed aynı sonucu veriyor.

## Faz 5 — Kalite, doküman, teslim (30 Aralık – 6 Ocak)

**Amaç:** Yeni özellik yok. Değerlendirilecek her şeyin eksiksiz ve doğru olması.

| Kim | Görev |
| :-: | :--- |
| A | ✅ Hata avı: uç durumlar (tümü bilinmeyen fenotip, tek kişilik soyağacı, tüm modeller tutarsız) |
| A | ✅ `04_TEST_REPORT.md`: son CI koşusundan test sayıları, kapsam, bilinen kısıtlar |
| A | ✅ `02_ARCHITECTURE.md`'yi koddaki son hâliyle karşılaştır, sapmaları düzelt |
| B | ✅ Hızlı erişilebilirlik ve mobil görünüm geçişi; demo öncesi elle kontrol listesi |
| B | ✅ 3 dk 50 sn Türkçe anlatımlı yerel demo ve zaman damgaları |
| Ortak | ✅ YZ günlüğü, canlı uygulama, sağlık ve CI bağlantıları. Liste dışı video adresi bekleniyor. |
| Ortak | Depo herkese açık, `main` korumalı. Yerel teslim taslağını video adresi eklendikten sonra son hâline getir. |

**Çıkış ölçütü:** Ödev notebook'undaki Bölüm 6 kontrol listesinin beş maddesi de işaretli.

---

## Her fazda süren işler

- **YZ günlüğü:** Her faz `03_AI_WORKFLOW.md`'ye en az bir gerçek kayıt ekler (başarılı prompt ya
  da YZ hatası + düzeltme). Son haftaya bırakılan günlük uydurma görünür.
- **Commit dağılımı:** Her iki kişi de her hafta commit atar; değerlendirme `git_history.txt`'e bakıyor.
- **Canlı kontrol:** Her faz sonunda canlı URL'de o fazın çıkış ölçütü elle denenir.

## Riskler

| Risk | Etki | Önlem |
| :--- | :--- | :--- |
| Render ücretsiz servisinin uykudan uyanması (30–60 sn) | Demo sırasında boş ekran | "Sunucu uyanıyor" göstergesi; videodan önce siteyi uyandır |
| Tam sayımın büyük soyağacında yavaşlaması | Zaman aşımı | `MAX_INDIVIDUALS`, `MAX_STATES`, Faz 3 performans testi |
| Yerleşim algoritmasının karmaşık ailelerde bozulması | Çirkin çizim | Akraba evliliği çizimi kapsam dışı (PRD); örnekler basit tutulur |
| Teslim tarihinin erken açıklanması | Faz 4–5 sıkışır | Faz 3 sonunda ürün teslim edilebilir; Faz 4'ün P2'leri ilk kesilir |
