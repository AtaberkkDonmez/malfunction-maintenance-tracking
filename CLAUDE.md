# CLAUDE.md

Bir kurumdaki cihaz arızalarını ve periyodik bakımlarını tek yerden takip eden Django prototipi.

## Sık kullanılan komutlar

```bash
source .venv/bin/activate
python manage.py runserver
python manage.py test
python manage.py makemigrations --check --dry-run
python prod_manage.py migrate   # yalnızca geliştirici çalıştırır
```

## Çalışma kuralları

- Tek seferde tek faz. İstenen fazın dışına çıkma, sonraki fazın kodunu önceden yazma.
- Planla çelişen veya planda olmayan önemli bir karar gerekiyorsa sor. Küçük ayrıntılarda en basit çözümü seç ve raporda belirt.
- `requirements.txt` dışına bağımlılık ekleme.
- Test çalıştırmadan "tamamlandı" deme. Doğrulayamadığın bir kriter varsa açıkça söyle.
- Kod, değişken, model ve commit adları İngilizce. Arayüz metinleri, hata mesajları ve README Türkçe.
- Gizli bilgileri (parola, `DATABASE_URL`, `DJANGO_SECRET_KEY`) koda, loga, commit'e veya rapora yazma.
- `prod_manage.py ...` komutlarını kendin çalıştırma. Komutu ver, geliştirici çalıştırsın.
- `git push` yapma. Commit için de onay iste ve küçük, anlamlı commit'ler öner.
- Her fazın sonunda: ne yapıldı, hangi testler geçti, elle nasıl denenir ve 3-5 önemli kararın kısa açıklaması raporla.

Ayrıntılar için `docs/PROJECT_PLAN.md`.
