from django.test import TestCase, Client
from django.urls import reverse
class DeploymentTests(TestCase):
    def test_health(self):
        self.assertEqual(Client().get('/healthz').status_code,200)
    def test_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/api/submit',{},content_type='application/json').status_code,403)
    def test_logout_get_rejected(self):
        self.assertEqual(Client().get('/logout').status_code,405)

from django.test import TestCase
from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from operations.models import PortalUser, Complaint
from operations.features import clean_image
from ai.engine import lexicon_scores
from core.services import create_complaint
from core import db
from views import auth_version

class WorkflowTests(TestCase):
    def setUp(self):
        self.user=PortalUser.objects.create(name='Test user',email='test@example.invalid',password_hash=make_password('long-test-password'))
        self.other=PortalUser.objects.create(name='Other',email='other@example.invalid',password_hash=make_password('long-other-password'))
        self.client=Client(); s=self.client.session; s['user_id']=self.user.pk; s['auth_version']=auth_version(self.user.password_hash); s.save()
    def test_create_and_owner_tracking(self):
        cid,_=create_complaint({'id':self.user.pk},'Water pipe leaking','Indore',24)
        self.assertTrue(Complaint.objects.filter(pk=cid).exists())
        self.assertEqual(self.client.get('/api/track/'+cid).status_code,200)
        self.assertEqual(Client().get('/api/track/'+cid).status_code,404)
        s=self.client.session; s['user_id']=self.other.pk;s['auth_version']=auth_version(self.other.password_hash);s.save()
        self.assertEqual(self.client.get('/api/track/'+cid).status_code,404)
        self.assertEqual(self.client.get('/receipt/'+cid+'.pdf').status_code,404)
        self.assertEqual(self.client.get('/evidence/'+cid).status_code,404)
    def test_bad_image(self):
        with self.assertRaises(ValueError): clean_image(SimpleUploadedFile('fake.jpg',b'not a photo'))
    def test_classifier_boundaries(self):
        a=lexicon_scores('The final report is currently pending, I am in a panic')
        self.assertEqual(a['Water Supply'],0); self.assertEqual(a['Electricity'],0)
        self.assertEqual(lexicon_scores('signal')['Water Supply'],0)
    def test_unauthorized_chat_tracking(self):
        cid,_=create_complaint({'id':self.other.pk},'Water pipe leaking','Indore',24)
        response=self.client.post('/api/chat',{'message':cid},content_type='application/json')
        self.assertEqual(response.status_code,200)
        self.assertNotIn('Deadline:',response.content.decode())
    def test_token_rotation(self):
        response=self.client.post('/api/v1/token',{},content_type='application/json')
        self.assertEqual(response.status_code,200); token=response.json()
        self.assertEqual(Client().get('/api/v1/notifications',HTTP_AUTHORIZATION='Bearer '+token['access']).status_code,200)
        self.assertEqual(Client().post('/api/v1/token/refresh',{'refresh':token['refresh']},content_type='application/json').status_code,200)
        self.assertEqual(Client().post('/api/v1/token/refresh',{'refresh':token['refresh']},content_type='application/json').status_code,401)

    def test_home_and_empty_register(self):
        client=Client()
        self.assertEqual(client.get('/').status_code,200)
        r=client.get('/register')
        self.assertEqual(r.status_code,200)
        self.assertNotIn('no such element',r.content.decode())

    def test_registration_verification(self):
        from django.core import mail
        from django.test import override_settings
        import re
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            c=Client()
            r=c.post('/register',{'name':'New citizen','email':'new@example.invalid','mobile':'1234567890','password':'test-password-123','consent':'yes'})
            self.assertRedirects(r,'/register/verify',fetch_redirect_response=False)
            self.assertFalse(PortalUser.objects.get(email='new@example.invalid').email_verified)
            self.assertNotIn('user_id',c.session)
            code=re.search(r'\b\d{6}\b',mail.outbox[-1].body).group()
            self.assertRedirects(c.post('/register/verify',{'code':code}),'/wizard',fetch_redirect_response=False)
            self.assertTrue(PortalUser.objects.get(email='new@example.invalid').email_verified)

    def test_routing_override(self):
        from operations.models import RoutingRule
        RoutingRule.objects.create(category='Water Supply',department='Test department',officer='Test officer',sla_hours={p:12 for p in ['Critical','High','Medium','Low']})
        cid,_=create_complaint({'id':self.user.pk},'Water pipe leaking','Indore',24)
        c=Complaint.objects.get(pk=cid)
        self.assertEqual(c.department,'Test department');self.assertEqual(c.base_hours,12)

    def test_appeal_and_private_export(self):
        cid,_=create_complaint({'id':self.user.pk},'Water pipe leaking','Indore',24)
        Complaint.objects.filter(pk=cid).update(status='Rejected')
        self.assertEqual(self.client.post('/appeal/'+cid,{'reason':'Problem remains unresolved'}).status_code,302)
        self.assertEqual(Complaint.objects.get(pk=cid).status,'Reopened')
        self.assertEqual(self.client.post('/appeal/'+cid,{'reason':'Repeat appeal'}).status_code,409)
        data=self.client.get('/privacy/export').json()
        self.assertEqual(data['profile']['email'],self.user.email)
        self.assertNotIn('password_hash',data['profile'])
        self.assertEqual(self.client.post('/privacy',{'confirm':'yes'}).status_code,302)
        self.assertEqual(self.client.get('/staff/settings').status_code,302)

    def test_progress_permissions(self):
        from operations.models import History
        cid,_=create_complaint({'id':self.user.pk},'Water pipe leaking','Indore',24)
        self.assertEqual(self.client.post('/staff/progress/'+cid,{'action':'Inspection completed','note':'Inspected'}).status_code,302)
        officer=PortalUser.objects.create(name='Officer',email='staff@example.invalid',password_hash=make_password('test-password'),role='officer',department='Water Supply')
        c=Client();s=c.session;s['user_id']=officer.pk;s['auth_version']=auth_version(officer.password_hash);s.save()
        self.assertEqual(c.post('/staff/progress/'+cid,{'action':'Inspection completed','note':'Inspected'}).status_code,302)
        self.assertTrue(History.objects.filter(complaint_id=cid,action='Inspection completed').exists())

    def test_nearby_distance(self):
        from operations.workflow import distance_m
        self.assertLess(distance_m(22.72,75.86,22.7205,75.86),150)
        self.assertGreater(distance_m(22.72,75.86,22.73,75.86),150)
