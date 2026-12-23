from django.db import migrations
from django.core.management import call_command

def cache_table(apps,schema_editor):
    call_command('createcachetable',database=schema_editor.connection.alias,verbosity=0)

class Migration(migrations.Migration):
    dependencies=[('operations','0001_initial')]
    operations=[migrations.RunPython(cache_table,migrations.RunPython.noop)]
