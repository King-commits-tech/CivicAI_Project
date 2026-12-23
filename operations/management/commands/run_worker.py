import time
from django.core.management.base import BaseCommand
from django.db import connection, transaction, close_old_connections
from core.services import run_escalation
from operations.features import deliver_mail
from operations.models import PortalSetting
from django.utils import timezone
class Command(BaseCommand):
    help='Run a single scheduler/email worker. Do not run multiple replicas.'
    def add_arguments(self,p): p.add_argument('--once',action='store_true')
    def handle(self,*args,**opts):
        while True:
            close_old_connections()
            try:
                with transaction.atomic():
                    if connection.vendor=='postgresql':
                        with connection.cursor() as cur: cur.execute('SELECT pg_advisory_xact_lock(614032)')
                    run_escalation(); deliver_mail(); PortalSetting.objects.update_or_create(key='worker_last_run',defaults={'value':timezone.now().isoformat()})
            except Exception as exc:
                self.stderr.write('Worker cycle failed: '+type(exc).__name__)
                if opts['once']: raise
            if opts['once']: return
            time.sleep(60)
