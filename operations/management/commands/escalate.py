from django.core.management.base import BaseCommand
from core.services import run_escalation
class Command(BaseCommand):
    help='Run one escalation cycle; schedule a single instance externally.'
    def handle(self,*args,**options):
        self.stdout.write(str(run_escalation()))
