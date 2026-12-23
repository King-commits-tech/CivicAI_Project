import os
from django.core.management.base import BaseCommand, CommandError
from core.seed import seed
class Command(BaseCommand):
    def handle(self,*args,**options):
        if os.getenv('DEMO_MODE','false').lower()!='true': raise CommandError('Set DEMO_MODE=true for isolated demo data only')
        seed()
