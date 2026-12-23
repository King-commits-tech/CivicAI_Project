from django.urls import path
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
import views

def adapt(view, methods):
    @require_http_methods(methods)
    def wrapped(request, **kw):
        if request.content_type == "application/json":
            import json
            try:
                if not isinstance(json.loads(request.body), dict): raise ValueError()
            except (ValueError, UnicodeError): return HttpResponse("Invalid JSON", status=400)
        result=view(request, **kw)
        if isinstance(result, tuple):
            result, status=result
            if isinstance(result,str): result=HttpResponse(result)
            result.status_code=status
        return HttpResponse(result) if isinstance(result,str) else result
    return wrapped

urlpatterns = [
    path('readyz', adapt(views.ready, ['GET'])),
    path('healthz', adapt(views.health, ['GET']), name='health'),
    path('', adapt(views.home, ['GET']), name='home'),
    path('login', adapt(views.login, ['GET', 'POST']), name='login'),
    path('register', adapt(views.register, ['GET', 'POST']), name='register'),
    path('forgot', adapt(views.forgot, ['GET', 'POST']), name='forgot'),
    path('logout', adapt(views.logout, ['POST']), name='logout'),
    path('chat', adapt(views.chat, ['GET']), name='chat'),
    path('my', adapt(views.my_complaints, ['GET']), name='my_complaints'),
    path('track', adapt(views.track, ['GET']), name='track'),
    path('track/<str:cid>', adapt(views.track, ['GET']), name='track'),
    path('admin', adapt(views.admin, ['GET']), name='admin'),
    path('report/<str:cid>', adapt(views.report, ['GET']), name='report'),
    path('api/chat', adapt(views.api_chat, ['POST']), name='api_chat'),
    path('api/submit', adapt(views.api_submit, ['POST']), name='api_submit'),
    path('api/track/<str:cid>', adapt(views.api_track, ['GET']), name='api_track'),
    path('api/feedback/<str:cid>', adapt(views.api_feedback, ['POST']), name='api_feedback'),
    path('api/confirm/<str:cid>', adapt(views.api_confirm, ['POST']), name='api_confirm'),
    path('api/notifications', adapt(views.api_notifications, ['GET']), name='api_notifications'),
    path('api/notifications/read', adapt(views.api_notifications_read, ['POST']), name='api_notifications_read'),
    path('api/admin/complaints', adapt(views.api_admin_complaints, ['GET']), name='api_admin_complaints'),
    path('api/admin/update/<str:cid>', adapt(views.api_admin_update, ['POST']), name='api_admin_update'),
    path('api/admin/analytics', adapt(views.api_analytics, ['GET']), name='api_analytics'),
    path('api/admin/timewarp', adapt(views.api_timewarp, ['POST']), name='api_timewarp'),
    path('transparency', adapt(views.transparency, ['GET']), name='transparency'),
    path('wizard', adapt(views.wizard, ['GET', 'POST']), name='wizard'),
]
import enhancements
urlpatterns += [path('otp',adapt(enhancements.otp,['GET','POST'])),path('my/export',adapt(enhancements.export_my,['GET'])),path('api/v1/draft',adapt(enhancements.draft,['GET','POST']))]
urlpatterns += [path('api/v1/'+str(p.pattern)[4:],p.callback) for p in list(urlpatterns) if str(p.pattern).startswith('api/') and not str(p.pattern).startswith('api/v1/')]
from operations import features
urlpatterns += [path('evidence/<str:cid>',adapt(features.evidence,['GET','POST'])),path('evidence/file/<int:pk>',adapt(features.evidence_file,['GET'])),path('receipt/<str:cid>.pdf',adapt(features.receipt,['GET'])),path('staff/map',adapt(features.staff_map,['GET']))]
from django.conf import settings
from django.http import FileResponse, JsonResponse

def public_asset(request,filename,content_type):
    return FileResponse((settings.BASE_DIR/'static'/filename).open('rb'),content_type=content_type)

def manifest(request):
    return JsonResponse({'name':'CivicAI Complaint Assistant','short_name':'CivicAI','start_url':'/','scope':'/','display':'standalone','theme_color':'#17365d','background_color':'#ffffff','icons':[{'src':'/static/icon.svg','sizes':'any','type':'image/svg+xml'}]})
urlpatterns += [path('manifest.webmanifest',manifest),path('sw.js',public_asset,{'filename':'sw.js','content_type':'application/javascript'}),path('offline',public_asset,{'filename':'offline.html','content_type':'text/html; charset=utf-8'})]
from operations.authflow import staff_mfa
urlpatterns += [path('staff/verify',adapt(staff_mfa,['GET','POST']))]
from operations import tokens
urlpatterns = [path(str(p.pattern), tokens.api_client(p.callback)) if str(p.pattern).startswith('api/v1/') and not any(str(p.pattern).startswith('api/v1/'+s) for s in ('chat','draft','submit')) else p for p in urlpatterns]
urlpatterns += [path('api/v1/token',adapt(tokens.exchange,['POST'])),path('api/v1/token/refresh',__import__('django.views.decorators.csrf',fromlist=['csrf_exempt']).csrf_exempt(adapt(tokens.rotate,['POST']))),path('api/v1/token/revoke',tokens.api_client(adapt(tokens.revoke,['POST'])))]

from operations import workflow
urlpatterns += [path('staff/settings',adapt(workflow.settings_page,['GET','POST'])),path('staff/progress/<str:cid>',adapt(workflow.progress,['GET','POST'])),path('appeal/<str:cid>',adapt(workflow.appeal,['POST'])),path('privacy',adapt(workflow.privacy,['GET','POST'])),path('privacy/export',adapt(workflow.privacy_export,['GET'])),path('help',adapt(workflow.help_page,['GET']))]

from operations.authflow import registration_verify
urlpatterns += [path('register/verify',adapt(registration_verify,['GET','POST']))]
