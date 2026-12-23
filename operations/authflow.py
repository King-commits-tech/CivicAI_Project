"""Email verification for staff password login and password recovery."""
import secrets, hashlib, hmac, time
from django.conf import settings
from django.core.mail import send_mail
from django.core.cache import cache
from django.contrib.auth.hashers import make_password
from django.http import HttpResponse
from django.shortcuts import redirect
from operations.models import PortalUser
from views import render_template, auth_version


def _digest(code):
    return hmac.new(settings.SECRET_KEY.encode(),code.encode(),hashlib.sha256).hexdigest()


def issue(request, user, purpose):
    ip='mail-ip:'+request.META.get('REMOTE_ADDR','unknown')
    key=f'mail-cool:{purpose}:{user.id}'
    if cache.get(ip,0)>=10 or not cache.add(key,True,30): return False
    cache.set(ip,cache.get(ip,0)+1,600)
    code=f'{secrets.randbelow(1000000):06d}'
    nonce=secrets.token_urlsafe(24)
    try:
        if send_mail('CivicAI verification',f'Your verification code is {code}. Valid for 10 minutes.',settings.DEFAULT_FROM_EMAIL,[user.email])!=1: return False
    except Exception: return False
    cache.set('verify:'+nonce,{'digest':_digest(code),'uid':user.id,'expires':time.time()+600,'attempts':0,'purpose':purpose},600)
    request.session['verification_nonce']=nonce
    return True


def verify(request, purpose):
    nonce=request.session.get('verification_nonce',''); key='verify:'+nonce
    record=cache.get(key)
    if not record or record['purpose']!=purpose or record['expires']<time.time() or record['attempts']>=5: return None
    code=request.POST.get('code','')
    if len(code)==6 and hmac.compare_digest(record['digest'],_digest(code)):
        if not cache.add('consumed:'+nonce,True,600): return None
        cache.delete(key); request.session.pop('verification_nonce',None)
        return PortalUser.objects.filter(pk=record['uid']).first()
    record['attempts']+=1; cache.set(key,record,max(1,int(record['expires']-time.time())))
    return None


def staff_mfa(request):
    if request.method=='POST':
        u=verify(request,'staff')
        if u and u.role in ('officer','admin'):
            request.session.flush(); request.session['user_id']=u.id; request.session['auth_version']=auth_version(u.password_hash); return redirect('/admin')
        return render_template(request,'verify.html',title='Staff verification',notice='Invalid or expired code. Start login again if needed.')
    return render_template(request,'verify.html',title='Staff verification')


def recovery(request):
    if request.method=='POST':
        if request.POST.get('action')=='send':
            u=PortalUser.objects.filter(email=request.POST.get('email','').strip().lower()[:254]).first()
            if u: issue(request,u,'reset')
            return render_template(request,'forgot.html',notice='If eligible, a code was sent.')
        pw=request.POST.get('password','')
        if not 12<=len(pw)<=128: return render_template(request,'forgot.html',notice='Use 12–128 password characters.')
        u=verify(request,'reset')
        if u:
            u.password_hash=make_password(pw); u.save(update_fields=['password_hash'])
            request.session.flush(); return redirect('/login')
        return render_template(request,'forgot.html',notice='Invalid or expired code.')
    return render_template(request,'forgot.html')


def registration_verify(request):
    if request.method=='POST':
        u=verify(request,'registration')
        if u and u.role=='citizen':
            u.email_verified=True;u.save(update_fields=['email_verified'])
            request.session.flush();request.session['user_id']=u.id;request.session['auth_version']=auth_version(u.password_hash)
            return redirect('/wizard')
        return render_template(request,'verify.html',title='Verify your email',notice='Invalid or expired code. Login again to request a new code.')
    return render_template(request,'verify.html',title='Verify your email')
