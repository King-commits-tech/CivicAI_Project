from getpass import getpass
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.hashers import make_password
from django.core.validators import validate_email
from core import db
from ai.training_data import DEPARTMENTS
class Command(BaseCommand):
    help='Create a staff account interactively, without a default password.'
    def add_arguments(self,p):
        p.add_argument('email'); p.add_argument('--name',required=True); p.add_argument('--role',choices=['admin','officer'],default='admin'); p.add_argument('--department')
    def handle(self,*args,**o):
        email=o['email'].strip().lower(); validate_email(email)
        if o['role']=='officer' and o['department'] not in DEPARTMENTS: raise CommandError('Choose a valid department')
        if db.query('SELECT id FROM users WHERE lower(email)=?',(email,),one=True): raise CommandError('Account already exists')
        pw=getpass('Password (12+ characters): ')
        if len(pw)<12 or pw!=getpass('Confirm password: '): raise CommandError('Invalid password or mismatch')
        db.execute('INSERT INTO users(name,email,password_hash,role,department,created_at) VALUES(?,?,?,?,?,?)',(o['name'],email,make_password(pw),o['role'],o['department'],db.now_s()))
        self.stdout.write('Staff account created')
