# Arıza ve Bakım Takip Sistemi

[![Testler](https://github.com/AtaberkkDonmez/malfunction-maintenance-tracking/actions/workflows/tests.yml/badge.svg)](https://github.com/AtaberkkDonmez/malfunction-maintenance-tracking/actions/workflows/tests.yml)

Bir kurumdaki cihazların arızalarını ve periyodik bakımlarını tek yerden takip eden Django prototipi. Personel arızayı bildirir, yönetici teknisyene atar, teknisyen çözüm notuyla kapatır ve her adım geçmişe yazılır.

**Canlı demo:** https://malfunction-maintenance-tracking.vercel.app

## Demo hesapları

| Kullanıcı adı | Rol |
|---|---|
| `demo.yonetici` | Yönetici |
| `demo.teknisyen` | Teknisyen |
| `demo.personel` | Personel |

Parola (üçü için aynı): DemohesaP.202627

Demo hesapları **salt okunurdur**: her sayfayı gezebilirsiniz, işlem butonları devre dışıdır ve sunucu yazma isteklerini reddeder. Tüm veriler kurgusaldır.

## Ekran görüntüleri

![Panel](docs/screenshots/dashboard.jpg)

| Arıza detayı | Bakım planları |
|---|---|
| ![Arıza detayı ve geçmişi](docs/screenshots/fault-detail.jpg) | ![Bakım planları](docs/screenshots/maintenance.jpg) |

Arıza akışı (liste, açık, atanmış, çözülüyor ve kapanmış kayıtlar):

![Arıza akışı](docs/screenshots/fault-flow.gif)

## Özellikler

- Giriş ve üç rol
- Cihaz envanteri: arama, kategori ve durum filtresi
- Arıza bildirme, atama, durum akışı ve işlem geçmişi
- Periyodik bakım planları ve bakım kayıtları; geciken ve 7 gün içindeki bakımlar
- Mükerrer bakım koruması: bir plana aynı tarihle ikinci kayıt girilemez
- Arıza o sırada değiştiği için kapatma, yeniden açma veya not ekleme reddedilirse yazılan metin kaybolmaz
- Role göre süzülen özet panel

| İşlem | Personel | Teknisyen | Yönetici |
|---|:---:|:---:|:---:|
| Cihazları ve bakım planlarını görme | ✓ | ✓ | ✓ |
| Cihaz ekleme, düzenleme | – | – | ✓ |
| Arıza bildirme | ✓ | ✓ | ✓ |
| Arızaları görme | Kendi bildirdikleri | Atananlar ve kendi bildirdikleri | Tümü |
| Teknisyen atama | – | – | ✓ |
| İşe başlama | – | Kendine atanan | – |
| Arıza kapatma | – | Kendine atanan | ✓ |
| Yeniden açma | – | – | ✓ |
| Arızaya not ekleme | Görebildiği | Görebildiği | ✓ |
| Bakım planı oluşturma, düzenleme | – | – | ✓ |
| Bakım yapıldı kaydı | – | ✓ | ✓ |

## Veritabanı şeması

```mermaid
erDiagram
    User ||--o{ Fault : "bildirir"
    User |o--o{ Fault : "atanır"
    Device ||--o{ Fault : "sahiptir"
    Fault ||--o{ FaultEvent : "geçmişi"
    User ||--o{ FaultEvent : "yapar"
    Device ||--o{ MaintenancePlan : "planlanır"
    MaintenancePlan ||--o{ MaintenanceRecord : "kayıtları"
    User ||--o{ MaintenanceRecord : "yapar"

    User {
        string username
        string role
        bool is_demo
    }
    Device {
        string code UK
        string name
        string category
        string location
        string status
    }
    Fault {
        string title
        string priority
        string status
        datetime closed_at
    }
    FaultEvent {
        string kind
        string from_status
        string to_status
        text note
    }
    MaintenancePlan {
        string title
        int interval_days
        date next_due_date
        bool is_active
    }
    MaintenanceRecord {
        date performed_on
        text note
    }
```

## İş akışı

```mermaid
stateDiagram-v2
    [*] --> Açık : bildir
    Açık --> Atandı : ata
    Atandı --> Çözülüyor : başla
    Çözülüyor --> Kapandı : kapat
    Kapandı --> Açık : yeniden aç
```

Yönetici, mükerrer veya hatalı kayıtları her açık durumdan notla kapatabilir; atanmış veya çözülen bir arızayı başka teknisyene atayabilir.

## Teknik kararlar

- **Neden Django?** Kimlik doğrulama, form doğrulama, CSRF koruması, migration ve yönetim paneli hazır gelir. Arayüz sunucuda üretilir, derleme adımı yoktur.
- **Neden yetki kontrolü sunucuda?** Butonu gizlemek yetkilendirme değildir; istek elle de gönderilebilir. Görünürlük tek yerde (`Fault.objects.visible_to`) tanımlıdır, göremediğiniz kayıt 404, işlem yapamadığınız kayıt 403 döner.
- **Neden `select_for_update`?** İki kişi aynı arızayı aynı anda değiştirirse ikinci işlem güncel durumu okuyup kuralları ona göre kontrol eder. (PostgreSQL'de satır kilidi alır; SQLite bunu yok sayar.)
- **Neden plan düzenlerken yalnızca değişen alanlar yazılır?** Düzenleme sayfası açıkken bir teknisyen bakım kaydederse sonraki tarih ilerler. Formun tamamı yazılsaydı bu tarih eskisiyle ezilir ve plan yeniden gecikmiş görünürdü.
- **Neden ayrı bir geçmiş tablosu?** Arıza kaydı yalnızca güncel durumu tutar. `FaultEvent` yalnızca eklenir; kimin neyi ne zaman yaptığı yeniden açmalardan sonra da kalır. Durum değişikliği ve olay aynı transaction içinde yazılır.
- **Neden giriş denemesi sınırı Vercel'de?** Aynı IP'den 10 dakikada en fazla 20 giriş denemesi yapılabilir; site ve yönetim paneli girişi bu sınırı paylaşır. Fazlası uygulamaya ve veritabanına ulaşmadan `429` ile reddedilir. Kural repoda değil Vercel güvenlik duvarındadır, yerelde çalışmaz ve proje taşınırsa yeniden kurulmalıdır.

## Yerel kurulum

Python 3.13 gerekir.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` içinde `DJANGO_SECRET_KEY` ve `DEMO_PASSWORD` değerlerini doldurun. Anahtar üretmek için:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Ardından:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

http://localhost:8000 adresinde demo hesaplarıyla giriş yapın. İşlemleri yerelde denemek için `python manage.py seed_demo --writable` komutunu çalıştırın; bu seçenek `DATABASE_URL` tanımlıyken reddedilir.

## Test

```bash
python manage.py test
```

Yerelde testler SQLite ile çalışır. Her push'ta GitHub Actions aynı testleri, canlıdaki gibi PostgreSQL 17 ile çalıştırır ve eksik migration olup olmadığını denetler.

## Bilinen sınırlar ve sonraki adımlar

- Arama, SQLite'ta Türkçe karakterlerde büyük/küçük harf eşleştirmesini tam yapmaz.
- Geçmiş tarihli bir bakım kaydı girilirse sonraki bakım tarihi geriye gidebilir.
- E-posta bildirimi, dosya yükleme, REST API ve çoklu kurum desteği kapsam dışıdır.
- Sıradaki adımlar: arıza fotoğrafı, CSV dışa aktarma ve cihaz QR kodu, e-posta bildirimi.

Geliştirme planı: [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)
