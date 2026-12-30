# Teslim paketi

GitHub deposu herkese açık ve `main` dalı korumalı. [Uygulama](https://kromozom-ruleti.onrender.com/),
[sağlık kontrolü](https://kromozom-ruleti.onrender.com/health) ve
[son `main` CI koşusu](https://github.com/DevVettel/kromozomRuleti/actions/runs/52758629480)
oturum açılmadan görüntülenebilir. [Demo videosu](https://youtu.be/_fozBM6NJHY) yayında.

## Teslimden önce

1. Ders yönergesinde 3–5 kişilik ekip belirtiliyor. Mevcut iki kişilik ekibin kabulünü
   ders sorumlusuyla doğrulayın. Yalnızca projeye katılmış kişileri bildirin.
2. Videoyu YouTube'a liste dışı veya herkese açık yükleyin. Bağlantının oturum açmadan
   oynatılabildiğini kontrol edin. Özel öğrenci numarası dosyasını veya ZIP'i paylaşmayın.
3. Teslim edilecek sürüm için son başarılı CI bağlantısını ve üç bölüm başlangıcını kontrol
   edin. Depoya yeni bir sürüm gönderilecekse değişiklikleri PR üzerinden, CI ve diğer
   ekip üyesinin onayıyla birleştirin. Yerel değişiklikler uzak depoda kendiliğinden görünmez.

## Arşiv üretimi

Öğrenci numaraları deponun dışında, GitHub kullanıcı adını numaraya eşleyen bir JSON
dosyasında kalır. Depodaki `student_id` alanları ve henüz yayımlanmamış video bağlantısı
`null` tutulur. Komutları depo kökünde Python 3.12 ile çalıştırın.

Video bağlantısı beklenirken yalnızca inceleme amaçlı bir taslak oluşturun.

```bash
python3.12 scripts/build_submission.py ../KromozomRuleti_TASLAK.zip \
  --student-ids ../ogrenci-numaralari.json --draft
```

Liste dışı bağlantıyı aldıktan sonra teslim paketini oluşturun.

```bash
read -r VIDEO_URL
python3.12 scripts/build_submission.py ../KromozomRuleti_Teslim.zip \
  --student-ids ../ogrenci-numaralari.json --demo-video-url "$VIDEO_URL"
unzip -t ../KromozomRuleti_Teslim.zip
```

Paketleyici `HEAD` sürümündeki dosyaları okur. Video adresi hem özel `SUBMISSION.json`
dosyasında hem `repo_bundle.txt` içindeki numarasız kopyada güncellenir. Bu seçenek
depo dosyalarını değiştirmez. Video adresi Git'teki dosyaya işlendiyse son komuttaki
`--demo-video-url` seçeneği çıkarılabilir. Araç YouTube adresinin biçimini kontrol eder.
Videonun izleme izinlerini ayrıca doğrulayın.

Arşivin kökünde yalnızca `SUBMISSION.json`, `repo_bundle.txt` ve `git_history.txt` olmalı.
Öğrenci numaraları yalnızca ilk dosyaya eklenir. Mevcut arşivin üzerine yazılmaz.
**TASLAK** yazan arşivi teslim etmeyin.
