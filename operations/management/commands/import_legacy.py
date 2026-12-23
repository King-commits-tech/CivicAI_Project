import sqlite3
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from django.core.management.color import no_style
from operations.models import PortalUser, Complaint, History, Notification, PortalSetting

class Command(BaseCommand):
    help='Import a backed-up legacy civicai.db into empty Django tables; original remains untouched.'
    def add_arguments(self,p): p.add_argument('source')
    @transaction.atomic
    def handle(self,*args,**opts):
        path=Path(opts['source']).resolve()
        if not path.is_file(): raise CommandError('Source not found')
        models=[PortalUser,Complaint,History,Notification,PortalSetting]
        if any(m.objects.exists() for m in models): raise CommandError('Destination must be empty')
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as src:
            src.row_factory=sqlite3.Row
            for m in models:
                allowed={f.attname for f in m._meta.concrete_fields}
                rows=src.execute('SELECT * FROM '+m._meta.db_table)
                count=0
                for r in rows:
                    data={k:v for k,v in dict(r).items() if k in allowed}
                    m.objects.create(**data); count+=1
                self.stdout.write(f'{m._meta.db_table}: {count}')
        if Complaint.objects.exclude(user_id__in=PortalUser.objects.values('id')).exists(): raise CommandError('Orphan complaints; import rolled back')
        with connection.cursor() as cur:
            for sql in connection.ops.sequence_reset_sql(no_style(),models): cur.execute(sql)
