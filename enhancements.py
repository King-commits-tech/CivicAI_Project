from django.http import JsonResponse, FileResponse, HttpResponse
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.core.cache import cache
from django.contrib.auth.hashers import make_password, check_password
from django.middleware.csrf import get_token
from django.views.decorators.http import require_POST
from django.conf import settings
from core import db
from views import current_user, login_required, render_template, auth_version
import secrets, time, json, csv

def otp(request):
    if request.method == 'GET':
        return render_template(request, 'otp.html')
    email=request.POST.get('email','').strip().lower()[:254]
    key='otp:'+email
    ip='otp-ip:'+request.META.get('REMOTE_ADDR','unknown')
    if request.POST.get('action')=='send':
        if cache.get(key+':cool') or cache.get(ip,0)>=10:
            return HttpResponse('Please wait before requesting another code.',status=429)
        cache.set(key+':cool',True,30); cache.set(ip,cache.get(ip,0)+1,600)
        user=db.query('SELECT * FROM users WHERE lower(email)=?',(email,),one=True)
        if user and user['role']=='citizen':
            code=f'{secrets.randbelow(1000000):06d}'
            cache.set(key,(make_password(code),0),600)
            try: send_mail('CivicAI login code',f'Your code is {code}. Valid for 10 minutes.',settings.DEFAULT_FROM_EMAIL,[email])
            except Exception: cache.delete(key)
        return render_template(request,'otp.html',notice='If eligible, a code has been sent.',email=email)
    record=cache.get(key)
    if record and record[1]<5 and check_password(request.POST.get('code',''),record[0]):
        cache.delete(key)
        user=db.query('SELECT * FROM users WHERE lower(email)=?',(email,),one=True)
        if user and user['role']=='citizen':
            if not cache.add('otp-used:'+record[0],True,600): return HttpResponse('Code already used',status=400)
            db.execute('UPDATE users SET email_verified=? WHERE id=?',(True,user['id']))
            request.session.flush(); request.session['user_id']=user['id']; request.session['auth_version']=auth_version(user['password_hash']); return redirect('/wizard')
    if record and record[1]<5: cache.set(key,(record[0],record[1]+1),60)
    return render_template(request,'otp.html',notice='Invalid or expired code.',email=email)

@login_required('citizen')
def export_my(request):
    response=HttpResponse(content_type='text/csv'); response['Content-Disposition']='attachment; filename="my-complaints.csv"'
    writer=csv.writer(response); writer.writerow(['ID','Category','Status','Created'])
    for r in db.query('SELECT id,category,status,created_at FROM complaints WHERE user_id=?',(current_user(request)['id'],)):
        writer.writerow([("'"+str(v)) if str(v).startswith(('=','+','-','@')) else v for v in r.values()])
    return response

@login_required('citizen')
def draft(request):
    uid=current_user(request)['id']; key=f'draft:{uid}'
    if request.method=='GET':
        row=db.query('SELECT value FROM settings WHERE key=?',(key,),one=True)
        return JsonResponse(json.loads(row['value']) if row else {})
    try:
        data=json.loads(request.body)
        if not isinstance(data,dict) or len(request.body)>12000: raise ValueError()
    except (ValueError,UnicodeError): return JsonResponse({'error':'Invalid draft'},status=400)
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,json.dumps(data,ensure_ascii=False)))
    return JsonResponse({'ok':True})
