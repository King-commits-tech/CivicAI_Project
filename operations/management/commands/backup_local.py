"""Offline maintenance command: snapshot SQLite using its backup API."""
from pathlib import Path
from datetime import datetime, timezone
import sqlite3, tempfile, zipfile
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
class Command(BaseCommand):
    help='Backup SQLite database and private evidence. Stop web and worker for consistent media.'
    def add_arguments(self,p): p.add_argument('directory')
    def handle(self,*args,**opts):
        cfg=settings.DATABASES['default']
        if cfg['ENGINE']!='django.db.backends.sqlite3': raise CommandError('Use PostgreSQL pg_dump and media snapshots for PostgreSQL')
        db=Path(cfg['NAME']).resolve()
        if not db.is_file(): raise CommandError('Database missing')
        dest=Path(opts['directory']).resolve();dest.mkdir(parents=True,exist_ok=True)
        out=dest/('civicai-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'.zip')
        with tempfile.TemporaryDirectory() as t:
            snap=Path(t)/'django.sqlite3'
            with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(snap) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise CommandError('Backup integrity check failed')
            with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
                z.write(snap,'django.sqlite3')
                for p in Path(settings.MEDIA_ROOT).rglob('*'):
                    if p.is_file() and not p.is_symlink(): z.write(p,'private_media/'+p.relative_to(settings.MEDIA_ROOT).as_posix())
        self.stdout.write(str(out))
