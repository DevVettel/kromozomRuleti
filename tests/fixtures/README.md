# Örnek istek ve yanıtlar

Frontend, API uçları hazır olmadan (Faz 3) bu dosyalarla sahte veri üzerinde çalışır.
Hepsi `app/api/schemas.py`'deki modellere uyar ve gerçek motor çıktısından
üretilmiştir; elle düzenlemeyin.

| Dosya | Uç | Ne gösteriyor |
| :--- | :--- | :--- |
| `analyze_request.json` | `POST /api/analyze` gövdesi | Kistik fibrozis örneği |
| `analyze_response.json` | `POST /api/analyze` → `200` | Yalnızca AR tutarlı; diğer beşinin gerekçeleri |
| `analyze_response_multi.json` | `POST /api/analyze` → `200` | Üç model tutarlı (XLD ≈ %80, AD ≈ %20) |
| `risk_request_individual.json` | `POST /api/risk` gövdesi | Hemofili örneğinde III-2 bireyi |
| `risk_response_individual.json` | `POST /api/risk` → `200` | `estimates.individual` dolu |
| `risk_request_child.json` | `POST /api/risk` gövdesi | I-1 × I-2'nin sonraki çocuğu |
| `risk_response_child.json` | `POST /api/risk` → `200` | `estimates.son` ve `estimates.daughter` dolu (AR: %25) |
| `roulette_request.json` | `POST /api/roulette` gövdesi | I-1 × I-2'den 20 çocuk, `seed: 42` |
| `roulette_response.json` | `POST /api/roulette` → `200` | Çekilen ebeveyn genotipleri, çocuklar ve kümülatif oran |
| `samples_response.json` | `GET /api/samples` → `200` | Örnek listesi |
| `sample_detail_response.json` | `GET /api/samples/{id}` → `200` | Hemofili örneği, soyağacıyla |
| `error_422_structural.json` | herhangi bir uç → `422` | Döngü içeren soyağacı |
| `error_404_not_found.json` | `GET /api/samples/{id}` → `404` | Olmayan örnek |

Frontend için önemli kurallar:

- Her model kartında `status` alanına bakın: `consistent`, `inconsistent`, `too_complex`.
  İmkânsız model bir hata değil, `200` içinde bir sonuçtur (ADR-05).
- `posterior`, `too_complex` modelde `null`'dır. Olasılıklar `[0, 1]` aralığında gelir;
  yüzdeye çevirmek frontend'in işidir.
- `violations[].individual` çizimde vurgulanacak bireydir (nadiren `null`); `related`
  ikincil vurgu içindir.
- Genotipleri kullanıcıya `display` alanıyla gösterin (`XᴰXᵈ`), `genotype` alanı koddaki
  kimliktir.
- `average.*.genotypes` her zaman boştur; modellerin genotip alfabeleri farklıdır.
- Rulette `children[].affected_ratio` o çocuğa kadarki gözlenen orandır (yakınsama
  grafiğinin y değeri); `expected_affected` grafikteki referans çizgisidir. Aynı `seed`
  her zaman aynı çocukları verir; `seed` gönderilmezse sunucu üretip yanıtta döner.

Şema ya da motor değişirse yeniden üretin:

```bash
python tests/fixtures/build.py
```

`tests/unit/test_fixtures.py` dosyalar eskiyince başarısız olur.
