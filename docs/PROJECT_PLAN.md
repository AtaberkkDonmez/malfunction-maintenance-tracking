# malfunction-maintenance-tracking: Proje Planı

Bu dosya, Claude Code'un projeyi faz faz geliştirmesi için tek referanstır. Repo kök dizininde `PROJECT_PLAN.md` adıyla durur.

---

## 0. Nasıl kullanılır

### Geliştirici için

1. Boş bir `malfunction-maintenance-tracking` klasörü aç ve bu dosyayı içine koy.
2. Klasörde Claude Code'u başlat ve ilk promptu gönder:

   ```text
   PROJECT_PLAN.md dosyasının tamamını oku. Yalnızca Faz 0'ı uygula.
   Başlamadan önce yapacaklarını kısa bir liste olarak göster ve onayımı bekle.
   Kabul kriterlerini tek tek doğrula, sonucu raporla ve dur.
   ```

3. Fazı kendin dene. Sorun yoksa sonraki faza geç:

   ```text
   PROJECT_PLAN.md dosyasını ve mevcut kodu oku. Yalnızca Faz N'i uygula.
   Başlamadan önce yapacaklarını kısa bir liste olarak göster ve onayımı bekle.
   Kabul kriterlerini tek tek doğrula, sonucu raporla ve dur.
   ```

4. Bir şey bozuksa ilerleme, önce düzelttir:

   ```text
   Faz N'de şu sorun var: <ne yaptım, ne bekledim, ne oldu, hata mesajı>.
   Önce nedenini bul ve açıkla, sonra yalnızca bunu düzelt. Mümkünse hatayı yakalayan bir test ekle.
   ```

### Claude Code için çalışma kuralları

- **Tek seferde tek faz.** İstenen fazın dışına çıkma, sonraki fazın kodunu önceden yazma.
- Planla çelişen veya planda olmayan önemli bir karar gerekiyorsa sor. Küçük ayrıntılarda en basit çözümü seç ve raporda belirt.
- Bölüm 2'deki listenin dışında bağımlılık ekleme.
- Test çalıştırmadan "tamamlandı" deme. Doğrulayamadığın bir kriter varsa açıkça söyle.
- Kod, değişken, model ve commit adları **İngilizce**. Arayüz metinleri, hata mesajları ve README **Türkçe**.
- Gizli bilgileri (parola, `DATABASE_URL`, `DJANGO_SECRET_KEY`) koda, loga, commit'e veya rapora yazma.
- Supabase'e yazan komutları (`prod_manage.py ...`) kendin çalıştırma. Komutu ver, geliştirici çalıştırsın.
- `git push` yapma. Commit için de onay iste ve küçük, anlamlı commit'ler öner.
- Her fazın sonunda şunları raporla: ne yapıldı, hangi testler geçti, elle nasıl denenir ve koddaki 3-5 önemli kararın kısa açıklaması.

---

## 1. Ürün özeti

**Amaç:** Bir kurumdaki cihazların arızalarını ve periyodik bakımlarını tek yerden takip etmek.

**Ana akış:** Personel arıza bildirir → yönetici teknisyene atar → teknisyen işe başlar, çözer ve çözüm notuyla kapatır → her adım geçmişe yazılır.

**Bu bir prototiptir.** Öncelik, uçtan uca çalışan, anlaşılır ve canlıda gösterilebilen bir uygulamadır.

### Prototipin kapsamı

- Giriş ve üç rol
- Cihaz envanteri
- Arıza kaydı, atama, durum akışı ve işlem geçmişi
- Basit periyodik bakım planı ve bakım kaydı
- Özet panel
- Demo verisi ve canlı yayın

### Kapsam dışı

Aşağıdakileri ekleme: herkese açık üyelik, e-posta veya SMS bildirimi, dosya yükleme, gerçek zamanlı güncelleme, REST API, mobil uygulama, çoklu kurum desteği, arka plan görevleri, Docker, Redis, Celery, React/Vue/Tailwind/Bootstrap.

---

## 2. Teknoloji

| Katman | Seçim | Not |
|---|---|---|
| Dil | Python 3.13 | `.python-version` ile sabitlenir. Vercel 3.12-3.15 destekler |
| Framework | Django 5.2 LTS | Güvenlik desteği Nisan 2028'e kadar |
| Arayüz | Django template + düz HTML, CSS, JavaScript | Aynı repo, derleme adımı yok |
| Yerel veritabanı | SQLite | Kurulum gerektirmez, testler canlı veriye dokunmaz |
| Canlı veritabanı | Supabase PostgreSQL | Yalnızca veritabanı olarak kullanılır |
| Yayın | Vercel | GitHub `main` dalından otomatik |

`requirements.txt`:

```text
Django>=5.2,<5.3
psycopg[binary]>=3.2,<4
dj-database-url>=3,<4
python-dotenv>=1,<2
```

### Mimari kararlar

- **Kimlik doğrulama Django'dadır.** Supabase Auth ve `supabase` istemci kütüphanesi kullanılmaz.
- **Yetkilendirme Django kodundadır.** Django veritabanına tek bir kullanıcıyla bağlanır, bu yüzden kullanıcı bazlı Row Level Security kullanılmaz.
- **Supabase Data API kapatılır.** Django tabloları `public` şemasında oluşur. Data API açık kalırsa bu tablolar Django'nun yetki kontrolleri dışından erişilebilir olabilir.
- **İş kuralları `services.py` dosyasındadır.** View'lar ince kalır: formu doğrular, servisi çağırır, yönlendirir.
- **Migration'lar deploy sırasında otomatik çalışmaz.** Geliştirici push'tan önce elle çalıştırır.

---

## 3. Klasör yapısı

```text
malfunction-maintenance-tracking/
├── CLAUDE.md
├── PROJECT_PLAN.md
├── README.md
├── manage.py
├── prod_manage.py
├── requirements.txt
├── vercel.json
├── .python-version
├── .gitignore
├── .env.example
├── config/            # settings, urls, wsgi
├── accounts/          # User modeli, roller, giriş, demo middleware
├── devices/           # cihaz envanteri
├── faults/            # arıza, geçmiş, services.py
├── maintenance/       # bakım planı ve kayıtları (Faz 7)
├── dashboard/         # özet panel (Faz 6)
├── templates/         # base.html, partials/, uygulama klasörleri
└── static/
    ├── css/           # tokens.css, base.css, components.css
    └── js/            # app.js
```

Uygulamaları yalnızca ait oldukları fazda oluştur.

---

## 4. Roller ve yetkiler

| İşlem | Personel (`STAFF`) | Teknisyen (`TECHNICIAN`) | Yönetici (`MANAGER`) |
|---|:---:|:---:|:---:|
| Cihazları görme | ✓ | ✓ | ✓ |
| Cihaz ekleme, düzenleme | – | – | ✓ |
| Arıza bildirme | ✓ | ✓ | ✓ |
| Arızaları görme | Kendi bildirdikleri | Atananlar ve kendi bildirdikleri | Tümü |
| Teknisyen atama, değiştirme | – | – | ✓ |
| İşe başlama | – | Yalnızca kendine atanan | – |
| Arıza kapatma | – | Yalnızca kendine atanan | ✓ |
| Yeniden açma | – | – | ✓ |
| Arızaya not ekleme | Görebildiği kayıtlara | Görebildiği kayıtlara | ✓ |
| Bakım planı oluşturma | – | – | ✓ |
| Bakım yapıldı kaydı | – | ✓ | ✓ |

Uygulama kuralları:

- `is_superuser` olan kullanıcı yönetici sayılır. Bunun için `User` üzerinde `is_manager` ve `is_technician` property'leri kullan, şablonlarda ve view'larda rol metni karşılaştırma.
- Görünürlük tek yerde tanımlanır: `Fault.objects.visible_to(user)`. Liste, detay, cihaz sayfası ve panel hep bunu kullanır.
- Kullanıcının göremediği kayıt **404**, görüp işlem yapamadığı kayıt **403** döner.
- Butonu gizlemek yetkilendirme değildir. Her kural sunucuda da kontrol edilir.
- Yeni kullanıcıları yönetici, Django admin üzerinden ekler. Kayıt olma sayfası yoktur.

### Demo hesapları

`User.is_demo = True` olan hesaplar salt okunurdur. Parolaları README'de herkese açık olacağı için canlı demoya kimse uygunsuz veri giremez ve sürekli denetim gerekmez.

- Bir middleware, demo kullanıcının `GET`, `HEAD`, `OPTIONS` dışındaki isteklerini **403** ile reddeder. Yalnızca giriş ve çıkış adresleri istisnadır.
- Middleware, `AuthenticationMiddleware`'den sonra gelir.
- Demo kullanıcılar `is_staff` veya `is_superuser` olamaz.
- Demo kullanıcı işlem butonlarını görür ama butonlar devre dışıdır. Sayfanın üstünde "Demo hesabı: salt okunur" bilgisi yer alır.

---

## 5. Veri modeli

Genel kurallar:

- `AUTH_USER_MODEL = "accounts.User"` **ilk migration'dan önce** tanımlanır.
- Kullanıcı ve cihaz ilişkilerinde `on_delete=PROTECT` kullanılır, geçmiş kaybolmaz.
- `created_at` alanları `default=timezone.now, editable=False` olur. Böylece demo verisi geçmiş tarihli oluşturulabilir.

### `accounts.User` (`AbstractUser`)

| Alan | Tip | Not |
|---|---|---|
| `role` | CharField, choices | `MANAGER`, `TECHNICIAN`, `STAFF`. Varsayılan `STAFF` |
| `is_demo` | BooleanField | Varsayılan `False` |

### `devices.Device`

| Alan | Tip | Not |
|---|---|---|
| `code` | CharField(30), unique | Envanter kodu, örn. `JEN-004`. Büyük harfe çevrilir |
| `name` | CharField(120) | |
| `category` | CharField, choices | `POWER` Güç, `NETWORK` Ağ, `MEASUREMENT` Ölçüm, `PRODUCTION` Üretim, `IT` Bilişim, `OTHER` Diğer |
| `location` | CharField(120) | |
| `serial_number` | CharField(80), blank | |
| `status` | CharField, choices | `ACTIVE` Aktif, `OUT_OF_SERVICE` Hizmet dışı, `RETIRED` Kullanımdan kaldırıldı |
| `created_at`, `updated_at` | DateTimeField | |

Cihaz silinmez, `RETIRED` yapılır. `RETIRED` cihaza yeni arıza açılamaz. Arıza durumu cihaz durumunu otomatik değiştirmez.

### `faults.Fault`

| Alan | Tip | Not |
|---|---|---|
| `device` | FK Device | |
| `title` | CharField(150) | |
| `description` | TextField | En fazla 2000 karakter (form doğrulaması) |
| `priority` | CharField, choices | `LOW` Düşük, `MEDIUM` Orta, `HIGH` Yüksek, `CRITICAL` Kritik |
| `status` | CharField, choices | Bölüm 6 |
| `reported_by` | FK User | |
| `assigned_to` | FK User, null | |
| `resolution_note` | TextField, blank | |
| `created_at`, `updated_at` | DateTimeField | |
| `closed_at` | DateTimeField, null | |

`code` property'si kaydı `ARZ-0042` biçiminde gösterir ve `id` alanından üretilir.

Geçersiz veriyi veritabanı da engeller:

```python
class Meta:
    ordering = ["-created_at", "-id"]
    constraints = [
        models.CheckConstraint(
            name="fault_assignee_required",
            condition=~Q(status__in=["ASSIGNED", "IN_PROGRESS"]) | Q(assigned_to__isnull=False),
        ),
        models.CheckConstraint(
            name="fault_closed_at_matches_status",
            condition=Q(status="CLOSED", closed_at__isnull=False)
            | (~Q(status="CLOSED") & Q(closed_at__isnull=True)),
        ),
    ]
```

### `faults.FaultEvent` (işlem geçmişi)

| Alan | Tip | Not |
|---|---|---|
| `fault` | FK Fault, `related_name="events"` | |
| `actor` | FK User | İşlemi yapan |
| `kind` | CharField, choices | `CREATED`, `ASSIGNED`, `STARTED`, `CLOSED`, `REOPENED`, `NOTE` |
| `from_status`, `to_status` | CharField, blank | |
| `assignee` | FK User, null | Atama olaylarında atanan kişi |
| `note` | TextField, blank | |
| `created_at` | DateTimeField | |

Bu tablo yalnızca eklenir. Arayüzde ve admin'de düzenleme veya silme yoktur.

### `maintenance.MaintenancePlan` (Faz 7)

`device`, `title`, `interval_days` (1-3650), `next_due_date` (DateField), `is_active`, `created_at`

### `maintenance.MaintenanceRecord` (Faz 7)

`plan`, `performed_by`, `performed_on` (DateField), `note`, `created_at`

---

## 6. Arıza iş akışı

```text
Açık ──ata──▶ Atandı ──başla──▶ Çözülüyor ──kapat──▶ Kapandı
 ▲                                                      │
 └───────────────────── yeniden aç ─────────────────────┘
```

| Servis | Başlangıç durumu | Yeni durum | Kim | Kurallar |
|---|---|---|---|---|
| `create_fault` | – | `OPEN` | Herkes | Cihaz `RETIRED` olamaz |
| `assign_fault` | `OPEN`, `ASSIGNED`, `IN_PROGRESS` | `ASSIGNED` | Yönetici | Atanan kişi aktif bir teknisyen olmalı ve mevcut atanandan farklı olmalı |
| `start_fault` | `ASSIGNED` | `IN_PROGRESS` | Atanan teknisyen | |
| `close_fault` | `IN_PROGRESS` | `CLOSED` | Atanan teknisyen | Çözüm notu zorunlu, `closed_at` dolar |
| `close_fault` | Kapalı olmayan her durum | `CLOSED` | Yönetici | Mükerrer veya hatalı kayıtlar için. Not zorunlu |
| `reopen_fault` | `CLOSED` | `OPEN` | Yönetici | Gerekçe zorunlu. `assigned_to`, `closed_at` ve `resolution_note` temizlenir, eski not geçmişte kalır |
| `add_note` | Her durum | Değişmez | Kaydı görebilen herkes | Not boş olamaz |

Her servis:

1. `transaction.atomic()` içinde çalışır.
2. Mevcut kaydı `select_for_update()` ile yeniden okur ve kontrolleri bu güncel kayıt üzerinde yapar.
3. Kaydı günceller ve **aynı transaction içinde** `FaultEvent` oluşturur.
4. Yetki yoksa `PermissionDenied`, geçiş geçersizse `InvalidTransition` fırlatır. View, `InvalidTransition` için kullanıcıya Türkçe mesaj gösterip detay sayfasına döner.

Durum değiştiren bütün istekler `POST` ve CSRF korumalıdır. `Fault` kaydı Django admin'de salt okunurdur, böylece iş akışı atlanamaz.

---

## 7. Sayfalar

| Adres | Sayfa | Faz |
|---|---|---|
| `/giris/`, `/cikis/` | Giriş, çıkış (çıkış `POST`) | 1 |
| `/` | Panel (Faz 6'ya kadar sade karşılama) | 1, 6 |
| `/cihazlar/` | Liste, arama, kategori ve durum filtresi | 3 |
| `/cihazlar/yeni/`, `/cihazlar/<id>/duzenle/` | Cihaz formu | 3 |
| `/cihazlar/<id>/` | Cihaz bilgisi ve görülebilen arızaları | 3, 4 |
| `/arizalar/` | Liste, arama, durum, öncelik ve cihaz filtresi | 4 |
| `/arizalar/yeni/` | Arıza bildirme (`?cihaz=<id>` ile ön seçim) | 4 |
| `/arizalar/<id>/` | Detay, işlemler, geçmiş | 4, 5 |
| `/bakim/` | Bakım planları, gecikenler üstte | 7 |
| `/admin/` | Django admin | 1 |

- Listelerde sayfa başına 20 kayıt vardır. Filtreler `GET` parametresidir ve sayfalama sırasında korunur.
- Liste sorgularında `select_related` kullan, N+1 sorgu oluşturma.
- Her listede boş durum metni ve ne yapılacağını söyleyen bir bağlantı bulunur.

---

## 8. Arayüz tasarımı

**Yön:** Kurumsal bir operasyon yazılımı. Sakin, düzenli ve bilgi yoğun. Dikkati renk değil, hizalama ve tipografi çeker.

### Renkler (`static/css/tokens.css`)

```css
:root {
  --bg: #F2F4F4;
  --surface: #FFFFFF;
  --border: #D3D9DB;
  --border-input: #7E8B93;
  --text: #1E262B;
  --text-muted: #56636B;

  --sidebar-bg: #1F2A30;
  --sidebar-text: #C9D2D6;
  --sidebar-active-bg: #2C3A42;

  --accent: #2B5A70;
  --accent-hover: #21485A;

  --open-text: #8A4B08;        --open-bg: #FBF1E3;
  --assigned-text: #2B5A70;    --assigned-bg: #E6EEF2;
  --progress-text: #4F5B1F;    --progress-bg: #EFF2E1;
  --closed-text: #47535A;      --closed-bg: #E9EDEE;
  --critical-text: #9B2C2C;    --critical-bg: #F9E9E8;

  --radius: 4px;
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;
  --space-4: 16px; --space-5: 24px; --space-6: 32px;

  --font: "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
}
```

Bileşenlerde renk kodu yazma, yalnızca bu değişkenleri kullan. Vurgu rengi yalnızca ana buton, bağlantı ve odak halkası içindir. Kırmızı yalnızca kritik öncelik, gecikme ve hata içindir.

### Yerleşim ve bileşenler

- **Masaüstü:** Solda 232px sabit menü, üstte sayfa başlığı ve sayfanın ana işlemi, altında içerik. İçerik sola hizalıdır, en fazla 1280px genişler.
- **Mobil (768px altı):** Menü bir butonla açılır. Tablolar kendi kapsayıcısında yatay kayar, sayfanın kendisi yatay kaymaz.
- **Yazı:** Gövde 15px, tablo 14px, sayfa başlığı 22px/600. Kod, tarih ve sayılarda `font-variant-numeric: tabular-nums`.
- **Tablo:** İnce yatay çizgiler, yaklaşık 44px satır, sola hizalı metin, sağa hizalı sayı. İlk sütundaki kod detay sayfasına bağlantıdır.
- **Durum etiketi:** Yazı ve açık zemin rengi birlikte kullanılır, anlam yalnızca renge bırakılmaz.
- **Buton:** Ana (dolu), ikincil (çerçeveli), tehlikeli (kırmızı yazı ve çerçeve). Her sayfada tek ana buton olur. Etiket yapılacak işi söyler: "Teknisyen ata", "Arızayı kapat".
- **Form:** Etiket alanın üstünde, hata mesajı alanın altında durur. Hata sonrası girilen veri korunur.
- **Geçmiş:** Detay sayfasında tarih, kişi, işlem ve nottan oluşan dikey zaman çizelgesi.
- **Tarih biçimi:** `24.12.2026 14:30`, saat dilimi `Europe/Istanbul`.

### Kaçınılacaklar

Gradyan, cam efekti, neon renk, büyük gölge, süs animasyonu, emoji, stok fotoğraf, kamuflaj deseni, silah veya hedef görseli, radar teması, gerçek şirket adı, logosu veya arma.

### Erişilebilirlik

Anlamsal HTML, her alana `label`, klavyeyle tam kullanım, görünür `:focus-visible` halkası ve en az 4.5:1 metin kontrastı. Temel işlemler JavaScript olmadan da çalışır. JavaScript yalnızca mobil menü ve kapatma/yeniden açma onayı gibi küçük iyileştirmeler içindir.

---

## 9. Yapılandırma

### `config/settings.py` için temel bölüm

```python
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

ON_VERCEL = bool(os.environ.get("VERCEL"))
DEBUG = not ON_VERCEL and os.environ.get("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY tanımlı değil.")

_hosts = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
_hosts += [
    os.environ.get("VERCEL_URL", ""),
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", ""),
]
ALLOWED_HOSTS = [h.strip() for h in _hosts if h.strip()]

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=0,
            ssl_require=True,
            disable_server_side_cursors=True,
        )
    }
elif ON_VERCEL:
    raise ImproperlyConfigured("Vercel ortamında DATABASE_URL zorunludur.")
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

if ON_VERCEL:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
```

Ayrıca:

- `LANGUAGE_CODE = "tr"`, `TIME_ZONE = "Europe/Istanbul"`, `USE_TZ = True`
- `STATIC_URL = "static/"`, `STATICFILES_DIRS = [BASE_DIR / "static"]`, `STATIC_ROOT = BASE_DIR / "staticfiles"`
- `WSGI_APPLICATION = "config.wsgi.application"`. `ASGI_APPLICATION` tanımlama.
- Django'nun varsayılan güvenlik middleware'lerini ve parola doğrulayıcılarını koru.

`disable_server_side_cursors=True` ve hazırlanmış ifadelerin (prepared statements) kapalı olması, Supabase transaction pooler için gereklidir. Django 5.2 ve psycopg 3 ikincisini varsayılan olarak kapalı tutar, bu ayarı açma.

### `.env.example`

```text
DJANGO_SECRET_KEY=
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DEMO_PASSWORD=
```

Yerel `.env` içine **`DATABASE_URL` koyma**. Böylece geliştirme ve testler SQLite'ta kalır.

### `.gitignore` en az şunları içerir

```text
.venv/
__pycache__/
db.sqlite3
staticfiles/
.env
.env.*
!.env.example
.vercel/
.DS_Store
```

### `prod_manage.py`

Supabase'e karşı yalnızca izin verilen komutları çalıştırır:

```python
"""manage.py komutlarını Supabase veritabanına karşı çalıştırır."""
import os
import sys
from pathlib import Path

from dotenv import dotenv_values

ALLOWED = {"check", "showmigrations", "migrate", "createsuperuser", "seed_demo"}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ALLOWED:
        sys.exit("İzin verilen komutlar: " + ", ".join(sorted(ALLOWED)))
    url = dotenv_values(Path(__file__).resolve().parent / ".env.supabase").get("DATABASE_URL")
    if not url:
        sys.exit(".env.supabase içinde DATABASE_URL bulunamadı.")
    os.environ["DATABASE_URL"] = url
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
```

### `vercel.json`

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "regions": ["fra1"],
  "git": {
    "deploymentEnabled": {
      "**": false,
      "main": true
    }
  }
}
```

- `fra1` Frankfurt'tur. Supabase projesini de Frankfurt'ta (`eu-central-1`) aç, yoksa her sorgu yavaşlar.
- Yalnızca `main` yayınlanır. Böylece diğer dallar canlı veritabanına bağlanmaz.
- Vercel, Django'yu `manage.py` üzerinden algılar ve `collectstatic` komutunu kendisi çalıştırır. `builds`, `routes` veya `api/` klasörü ekleme.

---

## 10. Fazlar

Her fazın ortak bitiş koşulu:

- `python manage.py check` ve `python manage.py test` hatasız çalışır.
- `python manage.py makemigrations --check --dry-run` eksik migration göstermez.
- Yeni sayfalar 1280px ve 375px genişlikte düzgün görünür.

### Faz 0: İskelet

**Yapılacaklar**
- Sanal ortam, bağımlılıklar, `config` projesi ve Bölüm 9'daki dosyalar
- `accounts` uygulaması ve özel `User` modeli (ilk migration'dan önce)
- `git init` ve kısa bir README taslağı
- En fazla 40 satırlık `CLAUDE.md`: projenin tek cümlelik özeti, sık kullanılan komutlar, Bölüm 0'daki çalışma kuralları ve "Ayrıntılar için `PROJECT_PLAN.md`" notu

**Kabul kriterleri**
- [ ] `python manage.py migrate` ve `runserver` yerelde çalışır.
- [ ] `accounts_user` tablosunda `role` ve `is_demo` alanları vardır.
- [ ] `git status` çıktısında `.env` ve `db.sqlite3` görünmez.

### Faz 1: Giriş, roller ve temel arayüz

**Yapılacaklar**
- `tokens.css`, `base.css`, `components.css`, `base.html` ve yan menü
- Türkçe giriş sayfası ve çıkış
- `is_manager`, `is_technician`, yetki yardımcıları ve salt okunur demo middleware'i
- Admin'de rol yönetimi
- Kullanıcıları oluşturan `seed_demo` komutu (kuralları Faz 8'de)
- Giriş sonrası sade karşılama sayfası

**Kabul kriterleri**
- [ ] Giriş yapmayan kullanıcı `/giris/` sayfasına yönlenir.
- [ ] Menü role göre değişir.
- [ ] Demo kullanıcının `POST` isteği 403 döner, çıkış yapabilir. İkisi de testlidir.

### Faz 2: İlk canlı yayın

Erken yayınlamak, dağıtım sorunlarını uygulama küçükken gösterir. Bölüm 11'deki adımları geliştiriciyle birlikte uygula.

**Kabul kriterleri**
- [ ] Canlı adreste giriş sayfası CSS ile birlikte açılır.
- [ ] Supabase'deki yönetici hesabıyla giriş ve çıkış yapılır.
- [ ] Supabase Data API kapalıdır.
- [ ] Var olmayan bir adres, hata ayrıntısı göstermeyen bir 404 sayfası döner.

### Faz 3: Cihaz envanteri

**Yapılacaklar**
- `Device` modeli, admin kaydı, liste, detay, ekleme ve düzenleme
- Arama (kod, ad, konum), kategori ve durum filtresi, sayfalama
- `seed_demo` komutuna örnek cihazlar

**Kabul kriterleri**
- [ ] Yönetici cihaz ekler ve düzenler, diğer roller 403 alır (testli).
- [ ] Aynı envanter kodu ikinci kez girilince anlaşılır bir form hatası çıkar.
- [ ] Sayfa değişince filtre korunur.

### Faz 4: Arıza kaydı

**Yapılacaklar**
- `Fault`, `FaultEvent`, `visible_to` ve `create_fault`
- Arıza bildirme formu, liste, filtreler ve detay sayfası
- Cihaz detayında o cihazın, kullanıcının görebildiği arızaları

**Kabul kriterleri**
- [ ] Yeni arıza `OPEN` durumunda oluşur ve geçmişe `CREATED` olayı yazılır.
- [ ] Personel başkasının arızasını listede göremez, adresini yazınca 404 alır (testli).
- [ ] `RETIRED` cihaza arıza açılamaz (testli).
- [ ] İki veritabanı kısıtı testlidir.

### Faz 5: İş akışı ve geçmiş

**Yapılacaklar**
- Bölüm 6'daki kalan servisler
- Detay sayfasında role ve duruma uygun işlem formları
- Zaman çizelgesi ve not ekleme

**Kabul kriterleri**
- [ ] Bölüm 6'daki her geçerli geçiş ve her rol kısıtı testlidir.
- [ ] Geçersiz geçişler kaydı değiştirmez ve olay oluşturmaz (testli).
- [ ] Notsuz kapatma ve gerekçesiz yeniden açma reddedilir.
- [ ] Bir arıza tarayıcıda baştan sona yürütülür: bildir, ata, başla, kapat, yeniden aç.

### Faz 6: Panel

**Yapılacaklar**
- Duruma göre arıza sayıları (filtrelenmiş listeye bağlantılı)
- Kapanmamış kritik arızalar
- En çok arıza kaydı olan 5 cihaz: HTML ve CSS ile yatay çubuk
- Son işlemler
- Personel ve teknisyen için aynı panelin kendi kayıtlarıyla sınırlı hali

**Kabul kriterleri**
- [ ] Sayılar, bağlantı verilen listenin kayıt sayısıyla aynıdır (testli).
- [ ] Panel, kullanıcının göremediği hiçbir kaydı içermez veya saymaz (testli).
- [ ] Hiç kayıt yokken panel düzgün görünür.

### Faz 7: Periyodik bakım

**Yapılacaklar**
- `MaintenancePlan`, `MaintenanceRecord`, liste ve formlar
- `complete_maintenance` servisi: kayıt oluşturur ve `next_due_date` alanını `performed_on + interval_days` yapar
- Durum, sorgu anında hesaplanır: gecikmiş, 7 gün içinde, planlı. Zamanlanmış görev kurulmaz.
- Panelde geciken bakımlar, cihaz detayında bakım geçmişi

**Kabul kriterleri**
- [ ] Bakım kaydı ve yeni tarih aynı transaction'da yazılır (testli).
- [ ] Gelecek tarihli bakım kaydı reddedilir.
- [ ] Bugün, dün ve 7 gün sonrası için durum hesabı testlidir.
- [ ] `RETIRED` cihazların planları listede ve panelde uyarı üretmez.

### Faz 8: Demo verisi, README ve son yayın

**`seed_demo` kuralları**
- Kurgusal veri üretir: 3 demo hesap (`demo.yonetici`, `demo.teknisyen`, `demo.personel`), giriş yapılamayan 3-4 ek kullanıcı, yaklaşık 15 cihaz, 40 arıza ve 10 bakım planı. Gerçek kişi, kurum veya askeri sistem adı kullanmaz.
- Tarihler son 90 güne yayılır, geçmiş olayları arıza durumlarıyla tutarlıdır.
- Tekrar çalıştırıldığında kayıtları çoğaltmaz ve demo olmayan verilere dokunmaz.
- Demo parolasını `DEMO_PASSWORD` değişkeninden alır, değişken yoksa durur.
- `--writable` seçeneği demo hesaplarını yazılabilir yapar. Yalnızca yerelde kullanılır, `DATABASE_URL` tanımlıysa komut bu seçeneği reddeder.

**README içeriği**
1. Projenin ne yaptığı (2-3 cümle) ve canlı demo bağlantısı
2. Demo hesapları ve salt okunur oldukları bilgisi
3. Ekran görüntüleri ve arıza akışını gösteren kısa bir GIF
4. Özellikler ve rol tablosu
5. Veritabanı şeması (Mermaid ER diyagramı) ve iş akışı
6. Teknik kararlar: neden Django, neden yetki kontrolü sunucuda, neden `select_for_update`, neden ayrı bir geçmiş tablosu
7. Yerel kurulum ve test komutları
8. Bilinen sınırlar ve sonraki adımlar

**Kabul kriterleri**
- [ ] `seed_demo` iki kez çalıştırılınca kayıt sayısı değişmez (testli).
- [ ] README'deki kurulum adımları temiz bir klasörde çalışır.
- [ ] Canlı sitede üç demo hesabı da denenir, yazma girişimleri reddedilir.
- [ ] Repoda ve git geçmişinde gizli bilgi yoktur.

---

## 11. Yayınlama

### Supabase

1. Frankfurt bölgesinde yeni bir proje oluştur ve veritabanı parolasını sakla.
2. Data API ayarlarında **Enable Data API** seçeneğini kapat.
3. **Connect** ekranından iki bağlantı adresini al:

   | Kullanım | Bağlantı | Port |
   |---|---|---|
   | Migration (kendi bilgisayarından) | Session pooler | 5432 |
   | Vercel | Transaction pooler | 6543 |

4. Session pooler adresini repo kökündeki `.env.supabase` dosyasına yaz: `DATABASE_URL=postgresql://...`
5. Parolada `@`, `#`, `/`, `:` gibi karakterler varsa URL kodlaması gerekir (`@` yerine `%40`).

### İlk kurulum

```bash
python prod_manage.py showmigrations
python prod_manage.py migrate
python prod_manage.py createsuperuser
```

Yönetici hesabında güçlü ve başka yerde kullanılmayan bir parola seç. `/admin/` herkese açık bir adrestir.

### Vercel

1. Repoyu GitHub'a gönder ve Vercel'de içe aktar.
2. Yalnızca **Production** ortamına şu değişkenleri ekle:
   - `DJANGO_SECRET_KEY`: yereldekinden farklı, yeni üretilmiş bir değer
   - `DATABASE_URL`: transaction pooler adresi
3. `VERCEL_PROJECT_PRODUCTION_URL` değerinin uygulamaya ulaşması için sistem ortam değişkenlerinin açık olduğunu kontrol et.
4. Özel alan adı eklersen onu `DJANGO_ALLOWED_HOSTS` değişkenine yaz.
5. Deploy et ve Faz 2 kriterlerini kontrol et.

Yeni bir anahtar üretmek için:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

### Sonraki her yayın

1. Testleri çalıştır.
2. Yeni migration varsa önce `python prod_manage.py migrate` çalıştır.
3. `main` dalına gönder ve canlı siteyi kontrol et.

Eski kod, yeni migration'dan sonra kısa süre daha çalışır. Bu yüzden bir alanı silerken önce onu kullanan kodu kaldırıp yayınla, alanı sonraki yayında sil.

### Ücretsiz plan notları

- Supabase ücretsiz projeleri 1 hafta hareketsizlikten sonra duraklatır. Başvuru göndermeden önce demoyu aç ve gerekirse projeyi panelden yeniden başlat.
- Vercel Hobby planı yalnızca ticari olmayan kişisel kullanım içindir.

---

## 12. Sık karşılaşılabilecek sorunlar

| Belirti | Olası neden |
|---|---|
| `DisallowedHost` veya 400 | Alan adı `ALLOWED_HOSTS` içinde değil |
| CSS yüklenmiyor | `STATIC_ROOT` eksik veya `{% static %}` kullanılmamış |
| Yerelden Supabase'e bağlanılamıyor | Direct connection adresi kullanılmış. Ücretsiz planda yalnızca IPv6'dır, session pooler kullan |
| `password authentication failed` | Parola URL kodlaması eksik veya kullanıcı adı `postgres.<proje-ref>` değil |
| `relation ... does not exist` | Canlı veritabanında migration çalıştırılmamış |
| Arama yerelde farklı sonuç veriyor | SQLite, Türkçe karakterlerde büyük/küçük harf eşleştirmesini tam yapmaz. PostgreSQL'de de dene |

---

## 13. Prototipten sonraki adımlar

Bunlar plan dışıdır, yalnızca ayrıca istenirse yapılır. Önerilen sıra:

1. GitHub Actions ile her push'ta test (PostgreSQL servisiyle)
2. Supabase Storage ile arıza fotoğrafı
3. CSV dışa aktarma ve cihazlar için QR kod
4. Giriş denemesi sınırlama
5. E-posta bildirimi
