# Kromozom Ruleti

**Soyağacını çiz, hangi kalıtım modellerinin mümkün olduğunu gerekçesiyle gör, sonraki
çocuğun riskini hesapla — ve ruleti çevir.**

> ⚠️ Kromozom Ruleti **eğitim amaçlı** bir araçtır. Sonuçları tıbbi tanı veya genetik
> danışmanlık yerine geçmez.

## Proje Özeti

Genetik derslerinde soyağacı sorusu çözen öğrenci genelde yalnızca cevabı ("otozomal
resesif") öğrenir, diğer modellerin *neden* elendiğini öğrenmez. Kromozom Ruleti bir
soyağacını altı kalıtım modeline (AD, AR, XLD, XLR, Y'ye bağlı, mitokondriyal) göre analiz
eder. Her imkânsız model için hangi bireyde hangi kuralın kırıldığını gösterir, mümkün
modelleri Bayes sonsalıyla sıralar ve seçilen bir birey ya da varsayımsal bir çocuk için
etkilenme ve taşıyıcılık olasılığını hesaplar. "Ruleti çevir" ise bu olasılıklara göre
çocuklar simüle eder; %25'in bir ailede gerçekte nasıl göründüğünü gösterir.

Ayrıntılar: [PRD](docs/01_PRD.md) · [Mimari](docs/02_ARCHITECTURE.md) ·
[YZ İş Akışı](docs/03_AI_WORKFLOW.md) · [Test Raporu](docs/04_TEST_REPORT.md) ·
[Yol Haritası](docs/ROADMAP.md) · [Teslim Paketi](docs/06_TESLIM.md)

## Canlı Erişim

[Canlı uygulamayı aç](https://kromozom-ruleti.onrender.com/) ·
[Sunucu ve veritabanı durumu](https://kromozom-ruleti.onrender.com/health) ·
[GitHub Actions](https://github.com/DevVettel/kromozomRuleti/actions/runs/52758629480) ·
[Demo videosu](https://youtu.be/_fozBM6NJHY) ·
[Demo akışı](docs/05_DEMO.md)

İlk açılışta ücretsiz sunucunun uyanması yaklaşık bir dakika sürebilir.

1. **Örnekleri aç** bağlantısına tıkla. **Kistik fibrozis (AR)** vakasını seçip editöre yükle.
2. **Analiz et** düğmesine bas. Otozomal dominant kartındaki gerekçeye ve ardından
   **Vurguyu çizimde gör** bağlantısına tıkla. Çizim, II-2 ile anne ve babasını işaretler.
3. **Risk hesabı** bölümünde I-1 ve I-2'yi seç. Bu örnekte sonraki çocuk için etkilenme
   olasılığı %25, taşıyıcılık olasılığı %50'dir.
4. **Ruleti çevir** bölümünde aynı çifti seçip başlangıç değerini (Seed) `12` yap.
   **100 çocuk simüle et** düğmesiyle beklenen %25 ile gözlenen %29'u karşılaştır.

Paylaşım bağlantısına sahip herkes kaydı düzenleyebilir. Yalnızca kurgusal aileler kullan.

## Teknolojiler

FastAPI (Python 3.12) · React + Vite + TypeScript · PostgreSQL (Neon) · Docker ·
GitHub Actions · Render

## Kurulum ve Çalıştırma

**Docker ile (önerilen):**

```bash
cp .env.example .env
docker compose up --build
# http://localhost:8000  ·  http://localhost:8000/health
```

**Yerel geliştirme:**

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --app-dir src/backend
```

Yerel backend kayıtları depo kökündeki `.kromozom.sqlite3` dosyasında tutar.
`http://127.0.0.1:8000/health` yanıtında `"database": "ok"` ile bağlantıyı doğrulayabilirsin.
Mevcut `.env` dosyanı kullanıyorsan yerel veritabanı seçimini `DATABASE_URL` belirler.

**Frontend (ayrı terminalde):**

```bash
cd src/frontend
npm ci
npm run dev   # http://localhost:5173 — /api ve /health istekleri :8000'e proxy'lenir
```

Backend çalışmadan arayüz geliştirmek için `src/frontend/.env.local` dosyasına
`VITE_API_MOCK=true` yaz: frontend sabit demo yanıtları döndüren sahte istemciyi kullanır
(gerçek hesap yapmaz). Canlıda bu değişken boş bırakılır. Sahte yanıtlar backend'in
`tests/fixtures/` örneklerinin kopyasıdır; backend bunları yeniden üretirse
`cd src/frontend && npm run fixtures:sync` çalıştır (`npm test` eskiyen kopyayı yakalar).

**Testler ve lint:**

```bash
pytest
ruff check . && ruff format --check .
cd src/frontend && npm run lint && npm run typecheck && npm test
```

## Canlıya Alma (Render + Neon)

Servis tanımı [`render.yaml`](render.yaml) dosyasındadır. İlk kurulum bir kez yapılır:

1. **Neon:** [neon.tech](https://neon.tech)'te Frankfurt (AWS `eu-central-1`) bölgesinde bir
   PostgreSQL projesi aç, bağlantı dizesini (`postgresql://…?sslmode=require`) kopyala.
2. **Render:** panelde **New → Blueprint** ile bu depoyu seç. `DATABASE_URL` sorulunca Neon
   dizesini yapıştır. Bu değeri depoya ya da sohbete yazma.
3. Deploy bitince `/health` yanıtında `"status": "ok"` ve `"database": "ok"` gör.
   `not_configured` görürsen `DATABASE_URL` girilmemiş, `503` görürsen veritabanına ulaşılamıyordur.

Sonrasında `main`'e her birleştirme, CI yeşilse otomatik yayına alınır. Tablolar uygulama
açılırken oluşturulur. Ücretsiz servis 15 dakika istek almazsa uyur; ilk açılış yaklaşık bir
dakika sürer.

## Ekip

| Üye | GitHub | Rol |
| :--- | :--- | :--- |
| Enes Öztürk | [@DevVettel](https://github.com/DevVettel) | Genetik motor, API, veritabanı |
| Emre Alma | [@emrealmaa](https://github.com/emrealmaa) | Frontend (SVG editör), DevOps, CI/CD |

Çalışma kuralları ve YZ asistanı sözleşmesi için: [CLAUDE.md](CLAUDE.md)
