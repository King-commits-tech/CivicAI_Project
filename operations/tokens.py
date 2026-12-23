"""Short-lived API access tokens with opaque, single-use rotating refresh tokens."""
import hashlib, hmac, secrets, time, json
import jwt
from functools import wraps
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.db import connection, transaction
from operations.models import PortalUser, PortalSetting
from views import current_user, login_required


def fingerprint(user):
    return hmac.new(settings.SECRET_KEY.encode(),user.password_hash.encode(),hashlib.sha256).hexdigest()


def key(token): return 'refresh:'+hashlib.sha256(token.encode()).hexdigest()


def issue(user):
    now=int(time.time()); refresh=secrets.token_urlsafe(32)
    claims={'sub':str(user.pk),'iat':now,'exp':now+900,'iss':'civicai','aud':'civicai-api','ver':fingerprint(user),'jti':secrets.token_hex(16)}
    PortalSetting.objects.create(key=key(refresh),value=json.dumps({'uid':user.pk,'exp':now+7*86400,'ver':claims['ver']}))
    return {'access':jwt.encode(claims,settings.SECRET_KEY,algorithm='HS256'),'refresh':refresh,'expires_in':900}


def bearer(request):
    raw=request.headers.get('Authorization','')
    if not raw.startswith('Bearer ') or len(raw)>4096: return None
    try:
        claims=jwt.decode(raw[7:],settings.SECRET_KEY,algorithms=['HS256'],audience='civicai-api',issuer='civicai',options={'require':['sub','iat','exp','ver','jti']})
        user=PortalUser.objects.filter(pk=int(claims['sub'])).first()
        if user and hmac.compare_digest(claims['ver'],fingerprint(user)) and not PortalSetting.objects.filter(key='revoked:'+claims['jti']).exists(): return user
    except (jwt.PyJWTError,ValueError,TypeError): pass
    return None


def api_client(view):
    @csrf_exempt
    @wraps(view)
    def wrapped(request,*args,**kwargs):
        if request.headers.get('Authorization'):
            user=bearer(request)
            if not user: return JsonResponse({'error':'Invalid access token'},status=401)
            request.portal_bearer=user
            return view(request,*args,**kwargs)
        return csrf_protect(view)(request,*args,**kwargs)
    return wrapped

@login_required()
def exchange(request):
    u=PortalUser.objects.get(pk=current_user(request)['id'])
    return JsonResponse(issue(u))

@transaction.atomic
def rotate(request):
    raw=json.loads(request.body or b'{}').get('refresh','')
    if not isinstance(raw,str) or len(raw)>128: return JsonResponse({'error':'Invalid token'},status=401)
    record=PortalSetting.objects.select_for_update().filter(pk=key(raw)).first()
    if not record: return JsonResponse({'error':'Invalid token'},status=401)
    data=json.loads(record.value); record.delete(); user=PortalUser.objects.filter(pk=data['uid']).first()
    if not user or data['exp']<time.time() or data['ver']!=fingerprint(user): return JsonResponse({'error':'Invalid token'},status=401)
    return JsonResponse(issue(user))

@login_required()
def revoke(request):
    raw=json.loads(request.body or b'{}').get('refresh','')
    if isinstance(raw,str) and len(raw)<=128:
        record=PortalSetting.objects.filter(pk=key(raw)).first()
        if record and json.loads(record.value)['uid']==current_user(request)['id']: record.delete()
    if request.headers.get('Authorization','').startswith('Bearer '):
        claims=jwt.decode(request.headers['Authorization'][7:],settings.SECRET_KEY,algorithms=['HS256'],audience='civicai-api',issuer='civicai')
        PortalSetting.objects.update_or_create(key='revoked:'+claims['jti'],defaults={'value':str(claims['exp'])})
    return JsonResponse({'ok':True})
