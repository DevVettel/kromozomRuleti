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
[YZ İş Akışı](docs/03_AI_WORKFLOW.md) · [Test Raporu](docs/04_TEST_REPORT.md)

## Canlı Erişim

- **Canlı uygulama:** _(deploy sonrası eklenecek)_
- **Health check:** _(deploy sonrası eklenecek)_/health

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

**Testler ve lint:**

```bash
pytest
ruff check . && ruff format --check .
```

## Ekip

| Üye | GitHub | Rol |
| :--- | :--- | :--- |
| Enes Öztürk | [@DevVettel](https://github.com/DevVettel) | Genetik motor, API, veritabanı |
| Emre Alma | [@emrealmaa](https://github.com/emrealmaa) | Frontend (SVG editör), DevOps, CI/CD |

Çalışma kuralları ve YZ asistanı sözleşmesi için: [CLAUDE.md](CLAUDE.md)
