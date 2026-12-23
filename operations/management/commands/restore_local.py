from pathlib import Path, PurePosixPath
import sqlite3, zipfile, shutil, tempfile
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
class Command(BaseCommand):
    help='Restore a local backup into a NEW, empty directory; never overwrites existing data.'
    def add_arguments(self,p): p.add_argument('archive');p.add_argument('destination')
    def handle(self,*args,**opts):
        dest=Path(opts['destination']).resolve()
        if dest.exists(): raise CommandError('Destination must not exist')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as t:
            root=Path(t)/'restore';root.mkdir()
            with zipfile.ZipFile(opts['archive']) as z:
                names=set()
                for entry in z.infolist():
                    p=PurePosixPath(entry.filename)
                    if p.is_absolute() or '..' in p.parts or '\\' in entry.filename or ':' in entry.filename or entry.filename in names or not (entry.filename=='django.sqlite3' or (len(p.parts)>1 and p.parts[0]=='private_media')): raise CommandError('Unexpected archive member')
                    names.add(entry.filename);target=root.joinpath(*p.parts);target.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(entry) as src,target.open('xb') as dst: shutil.copyfileobj(src,dst)
                if 'django.sqlite3' not in names: raise CommandError('Database missing')
            with sqlite3.connect((root/'django.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
                if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise CommandError('Integrity check failed')
            root.rename(dest)
        self.stdout.write('Restored to new directory: '+str(dest))
