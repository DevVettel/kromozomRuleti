# Teslim Paketi

1. [Canlıya alma işini](https://github.com/DevVettel/kromozomRuleti/issues/7) tamamladıktan sonra
   canlı uygulama ve sağlık kontrolünü tarayıcıda aç. `/health` yanıtının `200` döndüğünü ve
   veritabanı durumunun `ok` olduğunu doğrula. URL'leri `README.md` ve `SUBMISSION.json` dosyasına yaz.
2. [Demo videosunu](https://github.com/DevVettel/kromozomRuleti/issues/31) YouTube'da herkese açık
   veya liste dışı yayımla. `SUBMISSION.json` içinde bağlantıyı ve videoda ölçtüğün üç zaman
   damgasını güncelle. Son başarılı `main` CI koşusunun bağlantısını `ci_run_url` alanına yaz.
3. Deponun oturum açmadan erişilebildiğini ve `main` dalının korunduğunu kontrol et. Ödev
   kontrol listesine göre Git'te gizli anahtar bulunmadığını ve dört zorunlu belgenin güncel
   olduğunu doğrula. Teslim değişiklikleri birleştikten sonra yerel `main` dalını güncelle.
4. Öğrenci numaralarını depo dışında bir JSON dosyasında, GitHub kullanıcı adlarına göre sakla.
   Örneğin `{"ornek-kullanici": "000000000"}`. Depo kökünde Python 3.12 ile paketi oluştur.
   Örnekteki ZIP dosyasının adını ekip adına göre değiştir.

   ```bash
   python3.12 scripts/build_submission.py ../EkipAdi_Teslim.zip --student-ids ../ogrenci-numaralari.json
   unzip -l ../EkipAdi_Teslim.zip
   ```

Paket yalnızca `SUBMISSION.json`, `repo_bundle.txt` ve `git_history.txt` dosyalarını içerir.
Komut dosyaları çalıştırıldığı andaki `HEAD` commit'inden hazırlar ve mevcut bir ZIP'in üzerine
yazmaz. Öğrenci numaralarını yalnızca özel teslim paketindeki `SUBMISSION.json` dosyasına ekler.
WebP görselleri `repo_bundle.txt` içinde Base64 biçiminde saklanır.
Paketleyici, zorunlu depo dosyalarını ve `SUBMISSION.json` alanlarını denetler. Üç demo
zaman damgasını `MM:SS` biçiminde gir (örneğin `01:40`). Bağlantıların erişilebilirliğini 1–3.
adımlarda kontrol et. Paketi teslim etmeden önce arşivdeki dosyaları açıp içeriğini kontrol et.
