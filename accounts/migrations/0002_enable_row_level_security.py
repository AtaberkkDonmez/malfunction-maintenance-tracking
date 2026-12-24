"""Supabase Data API açılırsa tabloların herkese açılmaması için RLS'yi açar.

İlke (policy) tanımlanmaz; böylece `anon` ve `authenticated` rolleri hiçbir satıra erişemez.
Django tabloların sahibi olarak bağlandığı için RLS'den etkilenmez. Sonradan eklenen
tablolar kapsanmaz, onlar için kendi migration'larında aynı işlem yapılmalıdır.
"""
from django.db import migrations

SQL = """
DO $$
DECLARE
    item record;
BEGIN
    FOR item IN
        SELECT tablename FROM pg_tables
        WHERE schemaname = current_schema() AND tableowner = current_user
    LOOP
        EXECUTE 'ALTER TABLE ' || quote_ident(item.tablename) || ' {action} ROW LEVEL SECURITY';
    END LOOP;
END
$$;
"""


def run(schema_editor, action):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(SQL.format(action=action))


def enable(apps, schema_editor):
    run(schema_editor, "ENABLE")


def disable(apps, schema_editor):
    run(schema_editor, "DISABLE")


class Migration(migrations.Migration):

    # Tüm tablolar oluştuktan sonra çalışmalı.
    dependencies = [
        ("accounts", "0001_initial"),
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("sessions", "0001_initial"),
        ("devices", "0001_initial"),
        ("faults", "0001_initial"),
        ("maintenance", "0001_initial"),
    ]

    operations = [migrations.RunPython(enable, disable)]
