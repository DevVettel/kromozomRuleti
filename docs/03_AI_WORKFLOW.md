# Yapay Zeka Kullanım ve Hata Günlüğü — Kromozom Ruleti

> Bu dosya proje boyunca **canlı** tutulur. YZ'nin kayda değer bir hızlandırma sağladığı ya da
> hata yaptığı her durumda, o PR içinde buraya bir kayıt eklenir (bkz. `CLAUDE.md` → "Bitti" tanımı).

## Kullanılan YZ Araçları

| Araç | Kim kullandı | Ne için |
| :--- | :--- | :--- |
| Claude Code (CLI) | Ekip | Proje fikri, PRD/mimari dokümanları, `CLAUDE.md` kural dosyası, iskelet |
| OpenAI Codex | Enes | Katkı kılavuzu, teslim paketi, dağıtım hatasının teşhisi ve tarayıcı testleri |

**Bağlam yönetimi:** Tüm araçlar kökteki `CLAUDE.md` dosyasını proje sözleşmesi olarak okur
(`AGENTS.md` aynı dosyaya yönlendirir). Kurallar tek yerde tutulduğu için araç değiştirildiğinde
davranış değişmez. Mimari kararlar `docs/02_ARCHITECTURE.md` içindeki ADR'lerde, YZ'nin
"neden böyle yapılmış?" sorusuna cevap bulacağı yerde durur.

## Başarılı Prompt Örnekleri

### 1. Proje fikri ve kapsamın daraltılması
- **Prompt (özet):** Ödev metni (notebook) verildi; "projeyi anla, fikir bul, iki kişi yapacağız,
  klon olmasın, farklı ama iyi bir şey istiyorum."
- **Süreç:** İlk tur öneriler (sekans sürüm kontrolü, varyant raporu, klonlama planlayıcı) iki kişi
  ve 4–5 hafta için fazla iddialı bulundu; "daha basit" geri bildirimiyle ikinci tur üç fikir
  üretildi. Her fikir, rubrikteki "hata/çakışma senaryosu" şartına doğal olarak uyup uymadığına
  göre değerlendirildi. Ödev örneğine (LabTrack, slot çakışması) mantıkça benzeyen fikir
  bilinçli olarak elendi.
- **Sonuç:** Kalıtım modeli çıkarımı seçildi; hata senaryosu uydurma bir validasyon değil,
  genetiğin kendi kuralı ("iki etkilenmemiş ebeveynden dominant etkilenmiş çocuk olmaz").

### 2. Sıradaki teslim işini belirleme
- **Prompt:** “Önce pull yap sonra sıradaki işi planlayıp uygula.”
- **Süreç:** Codex, açık işlerle PR'ları karşılaştırdı. Test raporu, mobil görünüm, demo senaryosu ve
  Render yapılandırması için PR bulunduğunu görünce teslim paketinin yerelde yapılabilen kısmına
  geçti. Ödevdeki ZIP içeriğini ve `main` dalının son başarılı CI koşusunu doğruladı.
- **Sonuç:** Teslim dosyaları aynı Git sürümünden üretilebilir. Paketleme komutu yer tutucu bağlantı
  içeren bir ZIP oluşturmadan hata verir.

### Canlıya alma ve demo denetimi

- **İstek** — “Sadece sayfa penceresini al kayda.”
- **Uygulama** — Codex, masaüstünden ayrı bir Chromium oturumunda yalnızca proje
  penceresini kaydetti. Otomatik denetimler, ekranda görünen beş elenmiş modeli,
  iki risk tablosunu ve yüz çekilişin sonucunu kontrol etti. Kurgusal kayıt ayrı
  bir oturumda açıldıktan sonra silindi.
- **Ses** — Türkçe anlatımda Sound ile oluşturulan kurgusal bir ses kullanıldı.
  Kimsenin sesi taklit edilmedi. Ekip üyelerinin numaraları kayıt dışında tutuldu.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1 — Dokümanlar arası sözleşme tutarsızlığı
- **Ne oldu:** YZ, `CLAUDE.md`'de imkânsız modelin `consistent: false` alanıyla döneceğini yazdı;
  aynı oturumda yazdığı `02_ARCHITECTURE.md`'deki örnek yanıt ise `status: "inconsistent"`
  kullanıyordu.
- **Neden önemli:** Kural dosyası YZ'nin kod yazarken okuduğu kaynak. Tutarsızlık kalsaydı
  backend bir alanı, frontend diğerini bekleyebilirdi; hata ancak entegrasyonda ortaya çıkardı.
- **Tespit ve düzeltme:** Dokümanlar repoya girmeden önce yapılan çapraz okumada fark edildi;
  `status` biçimi (üç değerli: `consistent` / `inconsistent` / `too_complex`) tek doğru kabul
  edildi ve `CLAUDE.md` buna göre düzeltildi.

### Vaka 2 — İstatistiksel olarak yanlış kabul ölçütü
- **Ne oldu:** "Ruleti çevir" özelliği eklenirken PRD'ye "10.000 çocukluk simülasyonda gözlenen
  oran teorik riske ±0.02 yakınsar" ölçütü yazıldı. Oysa mimaride (doğru biçimde) kardeşlerin
  aynı ebeveyn genotiplerini paylaştığı tasarlanmıştı. Ebeveyn genotipi belirsizse
  (ör. `DD` veya `Dd` olabilir) simülasyon, ortalama riske değil, çekilen ebeveyn
  genotipinin riskine yakınsar. Ölçüt, doğru çalışan bir kodu "hatalı" ilan ederdi.
- **Tespit ve düzeltme:** PRD ile mimari bölümün karşılaştırılmasıyla fark edildi. Ölçüt,
  ebeveyn genotiplerinin soyağacından kesin çıktığı bir aileyle sınırlandırıldı
  (etkilenmiş çocuklu iki etkilenmemiş ebeveyn, AR → ikisi de `Dd` → oran 0.25).
- **Ders:** Olasılıksal bir özelliğin kabul ölçütü yazılırken "neye koşullu?" sorusu açıkça sorulmalı.

### Vaka 3 — Dokümandaki örnek yanıtta imkânsız bir sayı
- **Ne oldu:** YZ, `02_ARCHITECTURE.md`'deki `POST /api/analyze` örnek yanıtını yazarken
  "iki etkilenmemiş ebeveyn, bir etkilenmiş kız" ailesi için AR'nin sonsalını `0.9612` olarak
  uydurmuştu. Bu ailede etkilenmiş kız diğer beş modelin hepsini eler (AD/XLD: etkilenmemiş
  ebeveynler, XLR: etkilenmemiş baba, YL: kadın, MT: etkilenmemiş anne); tek tutarlı model
  kalınca sonsal tanım gereği 1'dir. Gerçekçi görünen ama yanlış bu sayı, frontend'in mock
  verisine ya da bir kabul testine taşınabilirdi.
- **Tespit ve düzeltme:** API yanıt modelleri sabitlenirken (issue #12) örnek yanıtlar elle
  değil, motorun gerçek çıktısından üretildi (`tests/fixtures/build.py`) ve doküman bunlarla
  karşılaştırıldı; fark burada ortaya çıktı. Dokümandaki örnek gerçek değerle düzeltildi,
  `tests/unit/test_fixtures.py` örnek dosyaların motorla aynı kalmasını artık otomatik denetliyor.
- **Ders:** Dokümandaki sayısal örnekler "temsilî" bile olsa koddan üretilmeli; YZ'nin
  yazdığı makul görünen sayılar en zor fark edilen hatalardır.

### Vaka 4 — Yığılı PR'ların birleştirilmesinde kapanan PR
- **Ne oldu:** Faz 2–3 sonunda 13 açık PR vardı; bir kısmı birbirinin üstüne yığılıydı
  (ör. Emre'nin #38'i, #37'nin dalını taban alıyordu). YZ, `gh pr merge --delete-branch` ile
  #37'yi birleştirip dalını hemen sildi ve GitHub'ın bağlı PR'ı otomatik olarak `main`'e
  çevireceğini varsaydı. Çevirme gerçekleşmedi: tabanı silinen #38 birleşmeden **kapandı**.
- **Neden önemli:** Kapanan PR, frontend üyesinin Faz 3 işinin tamamıydı; fark edilmeseydi
  bu iş `main`'e hiç girmeyecek, git geçmişinde de "kapatıldı" olarak görünecekti.
- **Tespit ve düzeltme:** Her birleştirmeden sonra açık PR listesi kontrol edildi; #38'in
  listede olmadığı görüldü. Silinen dal eski SHA'sıyla geri itildi, #38 yeniden açılıp tabanı
  `main`'e çevrildi ve birleştirildi. Kalan 9 PR'lık backend zinciri için sıra değiştirildi:
  önce PR birleştirilir, sonra **bir üstteki PR'ın tabanı açıkça `main`'e çevrilir**, dal en
  son silinir.
- **Ders:** YZ'nin bir aracın yan etkisi hakkındaki varsayımı (burada GitHub'ın otomatik
  taban çevirmesi) geri alınması zor işlemlerden önce doğrulanmalı; toplu işlemde her adımın
  sonucu bir sonraki adımdan önce kontrol edilmeli.

### Vaka 5 — Mock'la geçen testler, gerçek backend'le çalışmayan paneller
- **Ne oldu:** Faz 3'te frontend, backend hazır olmadan mock istemciyle geliştirildi. YZ,
  risk ve örnek uçlarının tiplerini o sırada yalnızca **öneri** olan sözleşmeye göre yazdı
  (`target.kind`, `by_mode`, `averaged`, düz dizi örnek listesi). Backend sözleşmeyi #43'te
  farklı sabitledi (`target.type`, `modes[].estimates`, `average`, `{samples: [...]}`).
  Mock da aynı eski şekli döndürdüğü için tüm frontend testleri yeşildi; ama gerçek backend'e
  bağlanınca risk paneli ve örnek kütüphanesi çalışmıyordu.
- **Tespit ve düzeltme:** Faz 4'e başlamadan önce `api/types.ts`, `schemas.py` ve
  `tests/fixtures/` yan yana okununca fark edildi (#49). Tipler gerçek sözleşmeye uyduruldu;
  mock artık elle yazılmış sayılar yerine backend'in ürettiği örnek yanıtların kopyalarını
  kullanıyor ve `contract.test.ts` kopyaların backend'dekilerle aynı olduğunu denetliyor.
  Akış yerelde gerçek backend'le tarayıcıda uçtan uca denendi.
- **Ders:** Mock'a karşı yazılan testler yalnızca mock'u doğrular. Mock verisi sözleşmenin
  tek kaynağından (burada backend fixture'ları) türetilmeli ve kayma otomatik yakalanmalı.

### Vaka 6 — Docstring'in anlattığını yapmayan sıralama
- **Ne oldu:** YZ, olabilirlik sayımını yazarken (#9) `_parents_first` fonksiyonunun
  docstring'ine ve `02_ARCHITECTURE.md`'ye "dışarıdan evlenen kurucu ilk çocuğundan hemen
  önce atanır" diye yazdı. Kod ise bütün kurucuları kuşak 0 sayıp sıranın başına yığıyordu;
  önbellek anahtarı olan sınır, kurucu sayısı kadar uzuyordu. Sonuçlar doğruydu, yalnızca
  sayım gereğinden pahalıydı. Bu yüzden kaba kuvvetle çapraz doğrulama testi geçti: rastgele
  küçük ailelerde sınır hiçbir zaman `MAX_STATES`'e yaklaşmıyordu.
- **Neden önemli:** Hata yalnızca performans gibi görünse de kullanıcıya yanlış sonuç
  gösteriyordu. Eksik penetranslı 32 bireylik bir ailede AD ve AR `too_complex` dönüyor,
  sonsal kalan modellere bölündüğü için ekranda **XLD %99,98** çıkıyordu; doğrusu XLD %72,
  AD %25, AR %2.
- **Tespit ve düzeltme:** #28'in uç durum taramasında geniş bir aile bilerek denendi ve
  774 ms süren analiz fark edildi. Sıra yazdırılınca docstring ile kodun ayrıştığı görüldü.
  Çocuklu kurucuların atanması ilk çocuklarına bırakıldı (#54); aynı aile 31 ms'de, bütün
  modeller çözülerek bitiyor. Düzeltme geri alınınca kırılan iki test eklendi (sınırın kısa
  kaldığını ve geniş ailenin `too_complex` olmadığını denetleyen).
- **Ders:** YZ'nin yazdığı docstring kodun ne yaptığını değil, ne yapması gerektiğini
  anlatabilir. Doğruluk testleri tek başına yetmez; "sonuç doğru ama yanlış yoldan" hataları
  için ara durumu (burada sınır uzunluğu) doğrudan ölçen bir test gerekir.

### Vaka 7 — İlk hata mesajı sonraki denemeyi açıklamadı

İlk dağıtımda SQLAlchemy veritabanı adresini ayrıştıramadı. Eski hataya dayanarak
aynı yönlendirmeyi tekrarlamak, ikinci denemede değişen hatayı gözden kaçırıyordu.
Kullanıcı kaldığı noktadan devam etmek isteyince Codex son dağıtımın kaydını ve
uygulamanın adresi nasıl işlediğini karşılaştırdı. Sürücü, bağlantı metninin bir
bölümünü port numarası olarak yorumlamıştı.

Neon'un ürettiği tek satırlık adres Render'daki `DATABASE_URL` alanına aktarıldı.
Uygulama kodu değiştirilmeden dağıtım tamamlandı. `/health` yanıtında hem
`status` hem de `database` alanının `ok` olduğu ve örnek analizin çalıştığı doğrulandı.
Hata ayıklarken son dağıtımı kontrol etmek ve bağlantı bilgilerini raporlara
kopyalamamak bu olayın iki önemli dersiydi.

Yerel sürümde ayrıca geçersiz adresler için genel bir hata mesajı eklendi.
İki regresyon testi, örnek gizli değerin biçimlendirilmiş yığın izinde yer
almadığını doğruluyor. Bu önlem geçmiş dağıtımların günlüklerini değiştirmez.
