# Arıza ve Bakım Takip Sistemi

Bir kurumdaki cihazların arızalarını ve periyodik bakımlarını tek yerden takip eden Django uygulaması. Bu bir prototiptir; geliştirme adımları için [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) dosyasına bakın.

## Yerel kurulum

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DJANGO_SECRET_KEY değerini doldurun
python manage.py migrate
python manage.py runserver
```

## Test

```bash
python manage.py test
```

## Durum

Faz 0 tamamlandı: proje iskeleti, özel kullanıcı modeli (`role`, `is_demo`).
