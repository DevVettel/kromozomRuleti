# Repository Guidelines

Katkıya başlamadan önce [CLAUDE.md](CLAUDE.md) dosyasındaki proje kurallarını oku.
Yeni özellikler için ürün gereksinimlerini, mimariyi ve yol haritasını `docs/` altında incele.

## Proje Yapısı

- `src/backend/app/` FastAPI uygulamasını içerir. Kalıtım mantığını `core/` içinde tut, bu katmana web çatısı, veritabanı, ağ veya dosya erişimi ekleme. `api/` istekleri doğrular, `db/` SQLAlchemy ile kalıcılığı yönetir.
- `src/frontend/src/` React ve TypeScript arayüzünü içerir. Bileşenler `components/`, SVG soyağacı yerleşimi `layout/`, API istemcisi ve örnek yanıtları `api/` altındadır.
- Backend testleri `tests/unit/` ve `tests/integration/`, API sözleşme örnekleri `tests/fixtures/` altındadır. Frontend testleri kaynak dosyalarının yanında bulunur.

## Kurulum ve Geliştirme

- İlk kurulumda `cp .env.example .env` çalıştır. `docker compose up --build` uygulamayı ve PostgreSQL'i başlatır. Uygulama `http://localhost:8000` adresinde çalışır.
- Yerel backend için Python 3.12 sanal ortamında `pip install -e ".[dev]"` çalıştır. `uvicorn app.main:app --reload --app-dir src/backend` geliştirme sunucusunu başlatır.
- `src/frontend/` içinde Node.js 22 ile `npm ci` çalıştır. `npm run dev` Vite sunucusunu başlatır. `npm run build` tipleri denetler ve üretim paketini oluşturur.

## Kod Stili

Python'da dört boşluk, tip ipuçları ve `snake_case` kullan. Ruff için satır uzunluğu 100 karakterdir. TypeScript'te iki boşlukla girintile, strict modu koru ve `any` kullanma. React bileşenlerini `PedigreeEditor.tsx` gibi `PascalCase` ile adlandır. Kod tanımlayıcılarını İngilizce, kullanıcı metinlerini Türkçe yaz. Kökte `ruff check .` ve `ruff format --check .`, frontend dizininde `npm run lint` ve `npm run typecheck` çalıştır.

## Testler

`pytest` tüm backend testlerini, `pytest tests/unit` yalnızca birim testlerini çalıştırır. CI, PostgreSQL 16 ile `pytest --cov=app --cov-report=term-missing` çalıştırır. `TEST_DATABASE_URL` tanımsızsa entegrasyon testleri bellek içi SQLite kullanır. Pytest dosyalarını `test_*.py` olarak adlandır. Frontend'de `npm test`, `*.test.ts` dosyalarını Vitest ile çalıştırır.

Her kalıtım kuralı için tutarlı ve tutarsız örnekleri, her yeni API ucu için başarı ve hata durumlarını test et. İmkânsız model `200` ve `status: "inconsistent"`, yapısal olarak geçersiz soyağacı `422` döndürür. API değişirse `docs/02_ARCHITECTURE.md` dosyasını güncelle. JSON örnekleri değişirse frontend dizininde `npm run fixtures:sync` çalıştır.

## Commit ve Pull Request

`feature/`, `fix/` veya `docs/` dalı aç. `fix(api): ...` ve `docs(test): ...` gibi Conventional Commits biçimini kullan. PR'da değişikliği ve testleri özetle, varsa ilgili issue'yu bağla. `main` ile birleştirmeden önce CI'ın geçmesini ve diğer ekip üyesinin onayını bekle. `.env` dosyasını veya gerçek kişisel verileri commit etme.
