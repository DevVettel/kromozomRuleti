# Sistem Mimarisi ve Tasarım — Kromozom Ruleti

## Sistem Mimarisi

Kromozom Ruleti tek bir Docker imajı olarak çalışır: FastAPI hem `/api/*` uçlarını hem de derlenmiş
React uygulamasını sunar. Veritabanı yönetilen bir PostgreSQL'dir (Neon). Bütün genetik
hesaplama, framework'ten bağımsız `core/` paketinde yaşar.

```mermaid
flowchart LR
    subgraph Browser["Tarayıcı"]
        UI["React + Vite SPA<br/>SVG soyağacı editörü<br/>analiz paneli"]
    end

    subgraph Render["Render Web Service — tek Docker imajı"]
        STATIC["Statik dosyalar<br/>(frontend/dist)"]
        API["FastAPI router'ları<br/>api/"]
        subgraph CORE["core/ — saf Python, I/O yok"]
            VAL["validate<br/>yapısal kontroller"]
            CON["constraints<br/>kısıt yayılımı"]
            LIK["likelihood<br/>tam sayım"]
            RISK["risk<br/>sonsal + birey riski"]
            ROUL["roulette<br/>seed'li çocuk simülasyonu"]
            VAL --> CON --> LIK --> RISK
            LIK --> ROUL
        end
        REPO["db/repository<br/>SQLAlchemy"]
        API --> CORE
        API --> REPO
    end

    DB[("Neon PostgreSQL")]

    UI -- "GET /" --> STATIC
    UI -- "HTTPS JSON /api/*" --> API
    REPO --> DB
```

### Katmanlar ve sorumluluklar

| Katman | Konum | Sorumluluk | Bağımlı olabileceği |
| :--- | :--- | :--- | :--- |
| Frontend | `src/frontend/` | Soyağacını çizmek, düzenlemek, analiz sonucunu göstermek | Yalnızca HTTP API |
| API | `src/backend/app/api/` | İstek doğrulama, `core`'u çağırma, HTTP kodlarına eşleme | `core`, `db` |
| Çekirdek | `src/backend/app/core/` | Tüm genetik mantık | Yalnızca standart kütüphane + pydantic |
| Veri | `src/backend/app/db/` | Soyağacı modelleri ile tablo satırları arasında dönüşüm, kalıcılık ve sorgular | SQLAlchemy, Pydantic, `core.models` |

Bağımlılık yönü `api → core` ve `api → db` biçimindedir. `core` yalnızca standart
kütüphaneyi ve Pydantic'i kullanır. Genetik mantık veritabanı ya da sunucu olmadan test edilir.

### Analiz akışı

```mermaid
sequenceDiagram
    actor U as Öğrenci
    participant FE as React editör
    participant API as POST /api/analyze
    participant V as core.validate
    participant R as core.risk.analyze
    participant C as core.constraints
    participant L as core.likelihood
    participant DB as analysis_runs

    U->>FE: "Analiz et"
    FE->>API: soyağacı JSON + parametreler
    API->>V: yapısal doğrulama
    alt döngü / cinsiyet-rol hatası
        V-->>API: StructuralError
        API-->>FE: 422 + hata ayrıntısı
    else yapı geçerli
        API->>R: soyağacı
        loop 6 kalıtım modeli
            R->>C: genotip kümelerini daralt
            alt bir küme boşaldı
                C-->>R: status=inconsistent + violations[]
            else tutarlı
                R->>L: daraltılmış uzayda tam sayım
                L-->>R: olabilirlik (MAX_STATES aşılırsa too_complex)
            end
        end
        R->>R: Bayes ile model sonsalları, best_mode
        R-->>API: Analysis
        API-->>FE: 200 + analiz sonucu
        FE-->>U: kartlar, ihlal eden bireyler vurgulu
        opt veritabanı yapılandırılmış
            API--)DB: arka plan görevi: süre + boyut + sonuç özeti
        end
    end
```

### Genetik motor

Motor her kalıtım modelini aynı soyut yapıyla ele alır: bir **genotip alfabesi**, cinsiyete
göre **izin verilen genotipler**, ebeveynlerden çocuğa **aktarım olasılığı** ve
genotipten fenotipe **penetrans**. Yeni bir model eklemek bu dört şeyi tanımlamaktır
(`core/modes.py`).

`D` hastalık alelidir, `d` normal alel. Varsayılanlar: penetrans = 1.0, fenokopi = 0,
hastalık alel frekansı `q` = 0.01, de novo mutasyon yok.

| Model | Kadın genotipleri | Erkek genotipleri | Etkilenmiş sayılır | Aktarım |
| :--- | :--- | :--- | :--- | :--- |
| **AD** otozomal dominant | DD, Dd, dd | DD, Dd, dd | en az bir `D` | Her ebeveynden 1/2 olasılıkla bir alel |
| **AR** otozomal resesif | DD, Dd, dd | DD, Dd, dd | yalnızca `DD` | Her ebeveynden 1/2 olasılıkla bir alel |
| **XLD** X'e bağlı dominant | XᴰXᴰ, XᴰXᵈ, XᵈXᵈ | XᴰY, XᵈY | en az bir `Xᴰ` | Kız: babanın X'i + annenin X'lerinden biri. Oğul: annenin X'lerinden biri + babanın Y'si |
| **XLR** X'e bağlı resesif | XᴰXᴰ, XᴰXᵈ, XᵈXᵈ | XᴰY, XᵈY | kadın `XᴰXᴰ`, erkek `XᴰY` | XLD ile aynı |
| **YL** Y'ye bağlı | XX (Y yok, tek genotip) | Yᴰ, Yᵈ | erkek `Yᴰ` | Oğul babanın Y'sini alır; kadın asla etkilenmez |
| **MT** mitokondriyal | Mᴰ, Mᵈ | Mᴰ, Mᵈ | `Mᴰ` | Çocuk annenin mitokondrisini alır, babanınkini asla |

Cinsiyeti bilinmeyen (`U`) bireylerde her iki cinsiyetin genotipleri birlikte değerlendirilir.

**Aşama 1 — Kısıt yayılımı (`core/constraints.py`).** Her bireye, fenotipiyle uyumlu
genotiplerin kümesi atanır (P(fenotip | genotip) > 0 olanlar). Ardından her çekirdek aile
`(baba, anne, çocuk)` üçlü bir kısıt olarak ele alınır ve AC-3 tarzı bir döngüyle her
kümeden *desteği olmayan* genotipler silinir: bir çocuk genotipi, ebeveyn kümelerindeki hiçbir
çiftten üretilemiyorsa silinir; bir ebeveyn genotipi, çocuğun kümesindeki hiçbir genotipe
katkı veremiyorsa silinir. Sabit noktaya ulaşılınca:

- Bir küme **boşaldıysa** model imkânsızdır. Kümeyi boşaltan kısıt (hangi aile, hangi
  birey, hangi fenotip) kaydedilir ve Türkçe bir gerekçeye çevrilir:
  *"AD imkânsız: III-2 etkilenmiş, ancak ebeveynleri II-1 ve II-2 etkilenmemiş. Tam
  penetransla etkilenmemiş bir ebeveyn D aleli taşıyamaz."*
- Hiçbir küme boşalmadıysa model tutarlıdır ve daraltılmış kümeler Aşama 2'ye geçer.

**Aşama 2 — Tam sayım (`core/likelihood.py`).** Ortak olasılık:

```
P(G, F | model) = Π_kurucu P(g_i | q)            # Hardy–Weinberg önseli
                × Π_kurucu-olmayan P(g_c | g_baba, g_anne)   # Mendel aktarımı
                × Π_herkes P(f_i | g_i)            # penetrans
```

Genotip atamaları "ebeveynler önce" sırasıyla derinlik öncelikli gezilir; dışarıdan
evlenen bir kurucu ilk çocuğundan hemen önce atanır. Çocuğun yalnızca ebeveynleriyle uyumlu
genotipleri denenir. Fenotipi bilinmeyen ve fenotipi bilinen torunu olmayan bireyler
toplamda 1'e katkı yaptığı için baştan budanır. Bir noktadan sonraki alt toplam yalnızca
henüz atanmamış çocuğu olan bireylerin genotipine bağlı olduğu için aynı sınır durumunun alt
toplamı önbellekten gelir; bu hâlâ tam sayımdır, yalnızca aynı toplam iki kez hesaplanmaz.
Bu sayede gezilen durum sayısı pratikte çok küçüktür (40 bireylik dört kuşaklı test ailesinde
AR için 442, eksik penetranslı 32 bireylik geniş ailede en çok ≈ 11.500). Yine de üst sınır `MAX_STATES` (200.000) aşılırsa model için
`status: "too_complex"` döner; sistem asla askıda kalmaz. Kısıt yayılımı aileleri tek tek
denetlediği için nadiren her aile tutarlı olup bütün tutarsız kalabilir; sayım bunu
olabilirlik 0 olarak yakalar ve model `no_joint_assignment` gerekçesiyle elenir.

**Aşama 3 — Sonsal ve risk (`core/risk.py`).**
- Model sonsalı: `P(model | F) ∝ P(F | model) · P(model)`, önsel tüm modeller için eşittir.
- Birey riski: `P(etkilenmiş)`, `P(taşıyıcı)` = ilgili genotip marjinallerinin toplamı.
- Varsayımsal çocuk: motor, seçilen ebeveynler için fenotipi bilinmeyen bir oğul ve bir kız
  ekleyip her ikisinin genotip marjinallerini hesaplar. API'deki birey sınırı, bu ekleme
  öncesinde istekle gelen soyağacına uygulanır.
- Model ortalamalı risk: `Σ_model P(model | F) · risk_model`.

**Rulet (`core/roulette.py`).** Varsayımsal çocuğun cinsiyetine (1/2) ve seçili model altındaki
koşullu genotip dağılımına göre `random.Random(seed)` ile örnekleme yapar. Çocuklar
birbirinden bağımsız örneklenmez: önce ebeveyn genotipleri sonsaldan bir kez çekilir, sonra
tüm kardeşler o ebeveynlerden üretilir. Bu, gerçek bir ailede kardeşlerin aynı ebeveyn
genotiplerini paylaşmasını doğru yansıtır (ör. ebeveynler `Dd × Dd` çekilirse oran 1/4'e,
`DD × dd` çekilirse 0'a yakınsar). Çift, iki marjinalin çarpımından değil ortak sonsaldan
(`likelihood.joint_distribution`) çekilir: ortak bir çocuğun fenotipi ebeveyn genotiplerini
birbirine bağlar (AD'de etkilenmiş çocuğun `D`'si ebeveynlerden yalnızca birinden gelmiş
olabilir; marjinaller çarpılsaydı imkânsız `dd × dd` çiftine olasılık kalırdı). Yanıt, her çocuğun sonucu ve kümülatif gözlenen oranı
içerir; frontend yakınsama grafiğini buradan çizer.

## Veritabanı Şeması (ERD)

```mermaid
erDiagram
    PEDIGREES ||--o{ INDIVIDUALS : "içerir"
    INDIVIDUALS |o--o{ INDIVIDUALS : "babası / annesi"
    PEDIGREES |o--o{ ANALYSIS_RUNS : "analiz edildi"

    PEDIGREES {
        uuid id PK
        string slug UK "paylaşım bağlantısı, tahmin edilemez"
        string title
        text description
        float allele_freq "q, varsayılan 0.01"
        float penetrance "varsayılan 1.0"
        timestamptz created_at
        timestamptz updated_at
    }

    INDIVIDUALS {
        uuid id PK
        uuid pedigree_id FK
        string key "soyağacı içinde benzersiz, ör. II-3"
        string label "görünen ad"
        string sex "M | F | U"
        string phenotype "affected | unaffected | unknown"
        uuid father_id FK "nullable, INDIVIDUALS.id"
        uuid mother_id FK "nullable, INDIVIDUALS.id"
        int sort_order "kardeşler arası çizim sırası"
    }

    ANALYSIS_RUNS {
        uuid id PK
        uuid pedigree_id FK "nullable: kaydedilmemiş soyağacı da analiz edilebilir"
        int individual_count
        int duration_ms
        jsonb summary "best_mode ve modes içindeki status, posterior"
        timestamptz created_at
    }
```

Kısıtlar:
- `UNIQUE (pedigree_id, key)` — bir soyağacında aynı anahtar iki kez kullanılamaz.
- `father_id` ve `mother_id` ya ikisi birlikte dolu ya ikisi birlikte boş (`CHECK`).
  Editör tek ebeveyn eklendiğinde fenotipi bilinmeyen bir eş otomatik oluşturur.
- Bir soyağacı silinince bireyleri de silinir (`ON DELETE CASCADE`); analiz kayıtları kalır
  ama bağlantıları `NULL` olur (`ON DELETE SET NULL`).

Tablolar `src/backend/app/db/tables.py`'dedir. Göç aracı (Alembic) kullanılmıyor: şema küçük
ve korunacak canlı veri yok; tablolar açılışta `create_all` ile kurulur, veritabanı o an
uykudaysa ilk istekte yeniden denenir. Soyağacı kaydedilmeden önce yapısal olarak doğrulanır,
böylece bozuk bir kayıt paylaşım bağlantısını açan herkese `422` döndüremez.

## API Özeti

İstek ve yanıt gövdeleri JSON biçimindedir. `204` yanıtının gövdesi yoktur.
API hata gövdesi `{"error": {"code": "...", "message": "Türkçe açıklama", "details": {...}}}`
biçimindedir. `/health`, veritabanına erişemediğinde de kendi durum gövdesini döndürür.

| Metot | Yol | Açıklama | Başarı | Hata |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Uygulama ve veritabanı durumu, sürüm | `200` | `503` (DB erişilemez) |
| `GET` | `/api/samples` | Ders kitabı örnek soyağaçlarının listesi | `200` | — |
| `GET` | `/api/samples/{sample_id}` | Bir örnek soyağacı | `200` | `404` |
| `POST` | `/api/analyze` | Soyağacını 6 modele göre analiz eder (durumsuz, kaydetmeden) | `200` | `422` (yapısal hata, geçersiz gövde) |
| `POST` | `/api/risk` | Birey veya varsayımsal çocuk riski | `200` | `422`, `404` (birey yok) |
| `POST` | `/api/roulette` | Seçilen iki ebeveynden `n` (1–10.000) çocuk simüle eder, `seed` ile tekrarlanabilir | `200` | `422`, `404` |
| `POST` | `/api/pedigrees` | Soyağacını kaydeder, paylaşım `slug`'ı döner | `201` | `422`, `503` |
| `GET` | `/api/pedigrees/{slug}` | Kayıtlı soyağacını getirir | `200` | `404`, `503` |
| `PUT` | `/api/pedigrees/{slug}` | Soyağacını günceller | `200` | `404`, `422`, `503` |
| `DELETE` | `/api/pedigrees/{slug}` | Soyağacını siler | `204` | `404`, `503` |

İstek/yanıt modelleri `src/backend/app/api/schemas.py`'de tanımlıdır. Örnek kütüphanesi,
analiz, risk, rulet ve ortak hata biçimi için üretilen JSON örnekleri `tests/fixtures/` altındadır.
Frontend bu örnekleri sahte veri olarak kullanır. Dosyaları `tests/unit/test_fixtures.py` denetler.

**`POST /api/analyze`** — gövde doğrudan soyağacıdır (`{"individuals": [...], "params": {...}}`).
Örnek yanıt (iki etkilenmemiş ebeveyn, bir etkilenmiş kız; kısaltılmış):

```json
{
  "modes": [
    {
      "mode": "AD",
      "name": "Otozomal dominant",
      "status": "inconsistent",
      "posterior": 0.0,
      "violations": [
        {
          "individual": "II-2",
          "related": ["I-1", "I-2"],
          "rule": "affected_child_needs_affected_parent",
          "message": "II-2 etkilenmiş, ancak ebeveynleri I-1 ve I-2 etkilenmemiş. Tam penetransla etkilenmemiş bir ebeveyn D aleli taşıyamaz."
        }
      ]
    },
    { "mode": "AR", "name": "Otozomal resesif", "status": "consistent", "posterior": 1.0, "violations": [] }
  ],
  "best_mode": "AR",
  "params": { "allele_freq": 0.01, "penetrance": 1.0 },
  "elapsed_ms": 4
}
```

Bu ailede etkilenmiş kız diğer beş modeli de elediği için AR'nin sonsalı 1'dir. Birden çok
model tutarlıysa sonsallar onların arasında bölünür (ör. hipofosfatemik raşitizm örneğinde
XLD ≈ 0.80, AD ≈ 0.20). `posterior`, `too_complex` modelde `null`'dır; bu durumda kalan
modellerin sonsalı yalnızca kendi aralarında bölündüğü için temkinle okunmalıdır.
`best_mode` sonsalı en yüksek tutarlı modeldir; eşitlikte (ör. bütün fenotipler bilinmiyorsa
hepsi 1/6) `AD, AR, XLD, XLR, YL, MT` sırasındaki ilk model seçilir, rulet de onu kullanır.
Hiçbir model tutarlı değilse `null`'dır.
`violations[].individual` çelişki tek bir bireye bağlanamadığında `null` olabilir.

**`POST /api/risk`** — gövde `{"pedigree": {...}, "target": {...}}`. Hedef iki türlüdür:
`{"type": "individual", "key": "III-2"}` ya da `{"type": "child", "father": "I-1", "mother": "I-2"}`.
Yanıt her model için `status`, `posterior` ve yalnızca tutarlı modellerde dolu `estimates`
taşır; `estimates` birey hedefinde `individual`, çocuk hedefinde `son` ve `daughter`
alanlarını doldurur. Her tahmin `affected`, `carrier` ve `genotypes[]`
(`genotype`, `display`, `probability`) içerir. `average`, tutarlı modellerin sonsalla
ağırlıklı ortalamasıdır (genotip listesi boş). Tutarlı model bulunamadığında `average`
`null` olur. Bilinmeyen birey `404`, rolüne uymayan ebeveyn (ör. kadın birey baba olarak)
`422` döner.

**`GET /health`** — `{"status", "version", "environment", "database"}`. `database`:
`ok`, `not_configured` (`DATABASE_URL` yok; uygulama yine sağlıklıdır, `200`) ya da
`unavailable` (`SELECT 1` başarısız; `status: "degraded"` ile `503`).

**Gözlemlenebilirlik.** Veritabanı yapılandırılmışsa başarılı `POST /api/analyze` istekleri,
yanıt gönderildikten sonra `analysis_runs`'a yazılır. Kayıt birey sayısını, `elapsed_ms`
süresini ve `best_mode` ile her modelin `status` ve `posterior` değerlerini içerir.
Kayıt yazılamazsa sunucu uyarı loglar.

**`GET /api/samples`** — `{"samples": [{"id", "title", "condition", "description",
"expected_mode", "individual_count"}]}`. **`GET /api/samples/{sample_id}`** buna ek olarak
`pedigree` ve risk panelinde önerilecek `risk_parents` çiftini döner.

**`POST /api/roulette`** — gövde `{"pedigree": {...}, "father": "I-1", "mother": "I-2",
"mode": "AR", "n": 100, "seed": 42}`. `mode` verilmezse sonsalı en yüksek tutarlı model,
`seed` verilmezse sunucunun ürettiği bir sayı kullanılır; ikisi de yanıtta döner, böylece aynı
istek aynı çocukları yeniden üretir. `n` 1–10.000 aralığındadır. Yanıt, ebeveynlerin bir kez
çekilen genotiplerini (`father`, `mother`: `key`, `genotype`, `display`), bu çift için bir
çocuğun etkilenme olasılığını (`expected_affected`), `affected_count`'u ve sırayla
`children[]`'ı (`sex`, `genotype`, `display`, `affected`, o çocuğa kadarki gözlenen oran
`affected_ratio`) taşır. Ebeveyn bulunamazsa `404`; rolüne uymayan ebeveyn, seçilen modelin
soyağacıyla çelişmesi ya da hiçbir modelin tutarlı olmaması `422` döner.

**`/api/pedigrees`** — `POST` ve `PUT` gövdesi `{"title": "...", "description": "...",
"pedigree": {...}}` (`title` 1–80, `description` en çok 500 karakter). Yanıt kaydın kendisidir:
`{"slug", "title", "description", "pedigree", "created_at", "updated_at"}`. `slug` 12
karakterlik rastgele bir dizedir ve paylaşım bağlantısının tek anahtarıdır: bağlantıyı bilen
herkes kaydı açabilir, güncelleyebilir ve silebilir (kullanıcı hesabı kapsam dışı). `PUT`
bireyleri bütünüyle değiştirir. `DATABASE_URL` tanımlı değilse ya da veritabanına
ulaşılamıyorsa bu uçlar `503 database_unavailable` döner; analiz, risk ve rulet veritabanı
olmadan çalışmaya devam eder.

**Yapısal hata (`422`) örneği:** `{"error": {"code": "invalid_pedigree", "message": "...",
"details": {"issues": [{"code": "cycle", "message": "...", "individuals": ["I-1", "II-1"]}]}}}`.

`status` değerleri: `consistent`, `inconsistent`, `too_complex`. Bir modelin imkânsız
olması bir **sonuçtur**, bu yüzden `200` içinde döner (bkz. ADR-05).

**Hata kodları** (`error.code`):

| Kod | Durum | Ne zaman |
| :--- | :--- | :--- |
| `invalid_pedigree` | `422` | Soyağacı yapısal olarak geçersiz; `details.issues[]` her sorunu bireyleriyle listeler |
| `validation_error` | `422` | Gövde şemaya uymuyor (eksik alan, yanlış tip, aralık dışı parametre); `details.errors[]` alanın yolunu (`loc`) verir |
| `unknown_individual` | `404` | Risk hedefindeki ya da rulet için seçilen birey soyağacında yok |
| `wrong_parent_sex` | `422` | Çocuk riski ya da rulet için seçilen baba erkek ya da anne kadın değil |
| `mode_inconsistent` | `422` | Rulet için seçilen model soyağacıyla çelişiyor |
| `no_consistent_mode` | `422` | Model seçilmedi ve soyağacını açıklayan hiçbir model yok |
| `too_complex` | `422` | Seçilen model için ebeveyn çiftinin dağılımı `MAX_STATES` içinde hesaplanamadı |
| `not_found` | `404` | Örnek, kayıtlı soyağacı (`slug`) ya da yol bulunamadı |
| `method_not_allowed` | `405` | Yol var ama metot yanlış |
| `http_error` | diğer | Yukarıdakilere girmeyen bir HTTP hatası (pratikte görülmez) |
| `database_unavailable` | `503` | Veritabanı yapılandırılmamış ya da erişilemiyor (yalnızca `/api/pedigrees`) |
| `internal_error` | `500` | Beklenmeyen hata; ayrıntı yalnızca sunucu loguna yazılır |

Analiz ve risk uçları önce yapısal doğrulamayı yapar. Risk hedefi, yapı geçerliyse çözülür.
Yanıttaki `elapsed_ms`, yapısal doğrulama ve hesaplama süresini içerir.

**Yapısal doğrulama.** Ebeveyn döngüsü, kendi kendisinin ebeveyni olma, ebeveyn rolüne
uymayan cinsiyet, var olmayan ebeveyn, tek ebeveyn ve yinelenen anahtar `422 invalid_pedigree`
ile sonuçlanır. Varsayılan `MAX_INDIVIDUALS` sınırı 40'tır. Sınır aşılırsa
`error.details.issues[].code` alanı `too_many_individuals` olur. Parametreler şema düzeyinde
denetlenir. `allele_freq ∉ (0, 0.5]` veya `penetrance ∉ (0, 1]` ise `422 validation_error` döner.

## Mimari Kararlar (ADR)

### ADR-01: Genetik motor iki aşamalı — kısıt yayılımı, sonra tam sayım
- **Bağlam:** Ürünün ayırt edici özelliği, bir modelin *neden* imkânsız olduğunu açıklamak ve
  mümkün modeller arasında *sayısal* karşılaştırma yapmak. Literatürdeki standart yöntem
  Elston–Stewart "peeling" algoritmasıdır; verimlidir ama yalnızca olasılık üretir, bir
  çelişkiyi bireye bağlayan bir açıklama vermez ve döngülü soyağaçlarında ek karmaşıklık ister.
  Saf kaba kuvvet sayım ise 3ⁿ durumla 15 bireyin üstünde kullanılamaz.
- **Karar:** Önce her bireyin olası genotip kümesini AC-3 tarzı kısıt yayılımıyla daraltıyoruz;
  bir küme boşalırsa hangi kısıtın boşalttığını kaydedip gerekçe üretiyoruz. Tutarlı modellerde
  yalnızca daraltılmış uzayda, topolojik sırayla ve bilinmeyen yaprakları budayarak tam
  sayım yapıyoruz. Durum sayısı `MAX_STATES`'i aşarsa `too_complex` dönüyoruz.
- **Gerekçe:** Tek bir motor hem açıklama hem olasılık üretiyor; iki aşama bağımsız test
  edilebiliyor. Ders kitabı soyağaçlarında (≤ 40 birey, çoğu fenotipi bilinen) kısıt
  yayılımı kümeleri çoğunlukla 1–2 genotipe indirdiği için sayım hızlı. Döngülü
  soyağaçları ek kod gerektirmeden doğru hesaplanıyor.
- **Sonuç / bedel:** Çok büyük ve bilgisiz soyağaçlarında üstel davranış kalıyor; bunu
  kabul ediyoruz çünkü hedef kitle ders örnekleri. Gerekirse sayım katmanı arayüzü
  değişmeden peeling ile değiştirilebilir.

### ADR-02: Barındırma — tek Docker imajı Render'da, veritabanı Neon PostgreSQL'de
- **Bağlam:** Ücretsiz bir platformda, dışarıdan erişilebilir ve ders boyunca kesintisiz
  ayakta kalacak bir canlı ürün gerekiyor. Render'ın ücretsiz PostgreSQL'i 30 gün sonra
  siliniyor; değerlendirme tarihi teslimden sonra olabilir. Ücretsiz Render servisleri
  diskte kalıcı veri tutmuyor (SQLite seçeneğini eliyor).
- **Karar:** Uygulamayı Render Web Service üzerinde Dockerfile'dan çalıştırıyoruz; veritabanı
  için Neon'un süresiz ücretsiz PostgreSQL katmanını `DATABASE_URL` ile bağlıyoruz.
- **Gerekçe:** Veri teslimden sonra da korunuyor. Yerelde `docker compose up` aynı imajı
  yerel bir Postgres ile çalıştırıyor, böylece ortam farkı en aza iniyor.
- **Sonuç / bedel:** Render ücretsiz servisi uykudan uyanırken gecikme yaşanabilir.
  İlk yüklemede `/health` yanıtı gecikirse frontend "sunucu uyanıyor" göstergesini açar.

### ADR-03: Frontend aynı süreçten statik olarak sunuluyor
- **Bağlam:** Frontend'i ayrı bir platformda (ör. Vercel) barındırmak iki deploy, CORS
  yapılandırması ve iki canlı URL demek.
- **Karar:** Multi-stage Dockerfile önce React uygulamasını derleyip `dist/`'i Python imajına
  kopyalıyor. FastAPI önce API ve sağlık yollarını eşleştiriyor. Öteki uygulama sayfalarına
  GET isteği geldiğinde varsa derlemedeki dosyayı, yoksa React'in `index.html` dosyasını sunuyor.
- **Gerekçe:** Tek URL, tek deploy, CORS yok, `SUBMISSION.json`'daki `live_url` ve
  `health_endpoint` aynı sunucuda. Geliştirmede Vite dev sunucusu `/api` ve `/health`
  isteklerini backend'e iletiyor.
- **Sonuç / bedel:** Frontend'deki küçük bir değişiklik de tüm imajın yeniden derlenmesini
  gerektiriyor; proje boyutunda bu önemsiz.

### ADR-04: Soyağacı yerleşimi için kendi SVG motorumuz
- **Bağlam:** Hazır soyağacı çizim kütüphaneleri ya terk edilmiş durumda, ya D3'e sıkı bağlı ve
  ağır, ya da çizimi bizim seçim/vurgulama ihtiyaçlarımıza (ihlal eden bireyi kırmızı
  çerçeveleme, iki ebeveyn seçme) uygun biçimde açmıyor.
- **Karar:** Kuşak ataması (kuruculardan en uzun yol), eşleri yan yana koyma ve çocukları
  eşlerin ortasının altına hizalamadan oluşan basit bir yerleşim algoritmasını
  `src/frontend/src/layout/` altında saf TypeScript fonksiyonu olarak yazıyoruz; React
  yalnızca sonucu SVG olarak çiziyor.
- **Gerekçe:** Yerleşim saf fonksiyon olduğu için Vitest ile test edilebiliyor; bağımlılık yok;
  standart soyağacı sembolleri (kare, daire, eşkenar dörtgen, dolu/boş, kuşak Romen
  rakamları) tam kontrolümüzde.
- **Sonuç / bedel:** Akraba evliliği döngülerinin estetik çizimi MVP dışında (PRD → Kapsam Dışı).

### ADR-05: İmkânsız kalıtım modeli bir hata değil, sonuçtur (`200`, `422` değil)
- **Bağlam:** "Bu soyağacı AD ile açıklanamaz" bir istemci hatası değil, kullanıcının tam da
  öğrenmek istediği şey. Öte yandan kendi kendisinin atası olan bir birey gerçek bir girdi
  hatası.
- **Karar:** İki tür sorunu ayırıyoruz. **Yapısal** hatalar (döngü, cinsiyet-rol uyumsuzluğu,
  eksik ebeveyn) `422` döner ve analiz yapılmaz. **Genetik** tutarsızlıklar `200` içinde
  model başına `status: "inconsistent"` ve `violations[]` olarak döner.
- **Gerekçe:** Frontend tek bir başarılı yanıtta altı modelin hepsini gösterebiliyor; altı
  modelin hiçbiri tutarlı değilse bile (ör. veri hatası şüphesi) kullanıcı gerekçeleri görüyor.
- **Sonuç / bedel:** İstemci, `200` yanıtın içindeki `status` alanını mutlaka okumalı; bu
  sözleşme frontend tiplerinde zorunlu alan olarak tanımlanıyor.
