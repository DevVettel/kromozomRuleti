# AGENTS.md

Bu projenin YZ kodlama asistanı kuralları **[`CLAUDE.md`](./CLAUDE.md)** dosyasındadır.
Cursor, Copilot, Codex veya başka bir araç kullanıyorsan, işe başlamadan önce o dosyayı
oku ve kurallarına uy. Kuralları iki yerde tutmuyoruz ki birbirinden kopmasınlar.

Özet (ayrıntı ve gerekçeler CLAUDE.md'de):

1. `src/backend/app/core/` saf Python'dır: framework, veritabanı, ağ veya dosya I/O yok.
2. Genetik kurallar yalnızca `core/`'da yazılır; frontend ve router'lar kural içermez.
3. Kalıtım modelinin imkânsız olması hata değil sonuçtur: `200` + `consistent: false`.
   `422` yalnızca yapısal olarak bozuk soyağacı içindir.
4. Her yeni kurala birim testi, her yeni endpoint'e entegrasyon testi (başarılı + hata).
5. `feature/*` dalı → PR → yeşil CI → ekip arkadaşı onayı → `main`.
6. `.env` ve gerçek kişisel veri asla repoya girmez.
