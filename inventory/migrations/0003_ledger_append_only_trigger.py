from django.db import migrations

CREATE = """
CREATE OR REPLACE FUNCTION inventory_ledger_append_only() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'inventory_inventoryledger is append-only (% refused)', TG_OP;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER inventory_ledger_append_only
    BEFORE UPDATE OR DELETE ON inventory_inventoryledger
    FOR EACH ROW EXECUTE FUNCTION inventory_ledger_append_only();
"""

DROP = """
DROP TRIGGER IF EXISTS inventory_ledger_append_only ON inventory_inventoryledger;
DROP FUNCTION IF EXISTS inventory_ledger_append_only();
"""


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(CREATE, params=None)


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DROP)


class Migration(migrations.Migration):
    dependencies = [("inventory", "0002_initial")]

    operations = [migrations.RunPython(forwards, backwards)]
