# Kromozom Ruleti — YZ Kodlama Asistanı Kuralları

Bu dosya projede kullanılan tüm YZ kodlama araçları (Claude Code, Cursor, Copilot) için
bağlayıcı proje sözleşmesidir. `AGENTS.md` bu dosyaya yönlendirir; kurallar tek yerde tutulur.

## 1. Proje nedir?

Kromozom Ruleti, bir soyağacı (pedigree) üzerinden bir özelliğin/hastalığın **kalıtım modelini**
çıkarsayan ve seçilen bireyler için **etkilenme / taşıyıcılık olasılığı** hesaplayan,
**eğitim amaçlı** bir web uygulamasıdır. Klinik tanı aracı değildir; arayüzde bu uyarı
her zaman görünür kalmalıdır.

Ürün vaadi: *"Soyağacını çiz, hangi kalıtım modellerinin mümkün olduğunu gerekçesiyle gör,
sonraki çocuğun riskini hesapla."*

Ayrıntılar: `docs/01_PRD.md` (ne yapıyoruz), `docs/02_ARCHITECTURE.md` (nasıl yapıyoruz),
`docs/ROADMAP.md` (hangi fazdayız, sırada ne var). Bir özelliğe başlamadan önce üçünü oku;
istenen iş içinde bulunulan fazın kapsamı dışındaysa bunu belirt.

## 2. Dizin düzeni

```
src/backend/app/
  core/     Saf genetik motoru (I/O YOK)  → models, validate, modes, constraints,
            likelihood, risk, roulette, samples
  api/      FastAPI router'ları (ince katman: doğrula → core'u çağır → döndür)
  db/       SQLAlchemy tabloları, oturum, repository
  main.py   Uygulama fabrikası, /health, statik frontend sunumu
  config.py Ortam değişkenleri (pydantic-settings)
src/frontend/    React + Vite + TypeScript (SVG soyağacı editörü)
tests/unit/        core/ için birim testleri
tests/integration/ API + DB entegrasyon testleri
docs/              Zorunlu 4 doküman
```

## 3. Mimari kuralları (ihlal edilemez)

1. **`core/` saf Python'dır.** İçinde `fastapi`, `sqlalchemy`, `httpx`, `os.environ`,
   dosya okuma/yazma importu OLAMAZ. Girdi/çıktı yalnızca `core/models.py`'deki pydantic
   modelleri ve temel tiplerdir. Bunu bozan değişiklik reddedilir.
2. **Genetik mantık tek yerde yaşar: `core/`.** Router'a, repository'ye veya React
   bileşenine kalıtım kuralı yazma. Frontend sadece çizer, düzenler ve backend'in
   döndürdüğünü gösterir.
3. **İki aşamalı motor korunur** (ADR-01): önce `constraints.py` genotip kümelerini
   daraltır ve tutarsızlıkları *gerekçesiyle* raporlar, sonra `likelihood.py` yalnızca
   daraltılmış uzayda tam sayım yapar. Sayımı kısıt yayılımını atlayarak çağırma.
4. **Tutarsızlık bir istisna değil, bir sonuçtur.** Bir kalıtım modelinin imkânsız olması
   `200 OK` içinde `status: "inconsistent"` + `violations[]` olarak döner. `4xx` yalnızca
   *yapısal* olarak bozuk soyağaçları içindir (döngü, kendi kendinin atası, erkek birey
   anne olarak atanmış vb.) → `422`.
5. Olasılıklar `float` olarak hesaplanır, API'de `[0, 1]` aralığında döner; yüzdeye çevirme
   frontend'in işidir.
6. Rastgelelik yalnızca `core/roulette.py`'de, dışarıdan verilen `seed` ile
   `random.Random(seed)` örneği üzerinden kullanılır. Global `random` kullanılmaz;
   aynı seed her zaman aynı sonucu verir (testler buna dayanır).

## 4. Kodlama standartları

- **Python 3.12**, tip ipuçları zorunlu. `ruff check` ve `ruff format` temiz olmalı.
- **TypeScript strict mode**, `any` yasak. `npm run lint` ve `npm run typecheck` temiz olmalı.
- Kod tanımlayıcıları (değişken, fonksiyon, sınıf) **İngilizce**; kullanıcıya görünen
  metinler, hata mesajları ve dokümanlar **Türkçe**.
- Genetik terimler sabit sözlükle kullanılır: `AD` otozomal dominant, `AR` otozomal resesif,
  `XLD` X'e bağlı dominant, `XLR` X'e bağlı resesif, `YL` Y'ye bağlı, `MT` mitokondriyal.
- Fonksiyonlar küçük ve tek amaçlı; bir dosya ~300 satırı geçiyorsa böl.
- Yorum *neden*'i açıklar, *ne*'yi değil. Genetik bir kural kodlanıyorsa yanına bir satırlık
  biyolojik gerekçe yaz (ör. `# Etkilenmiş baba Y'sini tüm oğullarına verir`).

## 5. Test kuralları

- `core/`'a eklenen **her kural** için `tests/unit/` altında en az bir test yazılır:
  biri modelin *tutarlı* olduğu, biri *tutarsız* olduğu soyağacı.
- **Her yeni endpoint** için `tests/integration/` altında en az bir başarılı ve bir hata
  durumu testi yazılır.
- Olasılık karşılaştırmalarında `==` kullanma; `pytest.approx(..., abs=1e-9)` kullan.
- Değişmezler test edilir: bir bireyin genotip olasılıkları toplamı 1'dir; tutarlı
  modellerin sonsal olasılıkları toplamı 1'dir.
- Ders kitabı vakaları (`core/samples.py`) aynı zamanda test fikstürüdür; bilinen
  cevaplarıyla test edilir (ör. iki taşıyıcı ebeveyn → çocuk riski 1/4).
- Komutlar: `pytest` (tümü), `pytest tests/unit` (hızlı), `cd src/frontend && npm test`.

## 6. Git ve iş akışı

- `main` korumalıdır; doğrudan push yok. Her iş `feature/<kisa-ad>`, `fix/<kisa-ad>`,
  `docs/<kisa-ad>` dalında yapılır ve PR ile birleştirilir.
- PR birleştirilmeden önce CI yeşil olmalı ve diğer ekip üyesi onaylamalıdır.
- Commit mesajları Conventional Commits: `feat(core): X'e bağlı resesif kısıtları`,
  `fix(api): ...`, `test: ...`, `docs: ...`, `ci: ...`.
- Küçük ve sık commit; son haftaya yığma (değerlendirmede commit dağılımına bakılıyor).

## 7. Güvenlik ve gizlilik

- `.env` asla commit edilmez. Yeni bir ortam değişkeni eklenirse `.env.example`'a
  açıklamasıyla eklenir.
- Gerçek hasta verisi, isim, TC kimlik no vb. kişisel veri saklanmaz. Bireyler yalnızca
  etiket (ör. "I-1", "Anne") ve cinsiyet/fenotip taşır.
- Kullanıcı girdisi pydantic ile doğrulanır; soyağacı boyutu sınırlıdır
  (`MAX_INDIVIDUALS`, varsayılan 40) — tam sayımın kötüye kullanımla patlamasını önler.

## 8. "Bitti" tanımı

Bir iş ancak şunların hepsi sağlandığında bitmiştir:
- [ ] Kod `core/` saflık kuralına uyuyor
- [ ] Testleri yazıldı, `pytest` ve frontend testleri yeşil
- [ ] Lint/format/typecheck temiz
- [ ] API değiştiyse `docs/02_ARCHITECTURE.md` → API Özeti güncellendi
- [ ] YZ belirgin bir hata yaptıysa `docs/03_AI_WORKFLOW.md`'ye not düşüldü

## 9. YZ asistanına özel notlar

- Emin olmadığın bir genetik kural için tahmin yürütme; kodu yazmadan önce kuralı ve
  kaynağını kullanıcıya sor veya `docs/02_ARCHITECTURE.md`'deki kural tablosuna bak.
- Yeni bağımlılık eklemeden önce gerekçesini belirt; mümkünse standart kütüphane yeterli.
- Büyük refaktörleri istenmeden yapma; istenen değişikliğin kapsamında kal.
