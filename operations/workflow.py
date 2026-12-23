"""Additional shared workflow services; all changes use existing complaint records."""
from datetime import timedelta
import json, math
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.db import transaction, connection
from django.utils import timezone
from ai.training_data import DEPARTMENTS
from core import db
from core.services import OPEN_STATUSES
from operations.models import Complaint, RoutingRule, RoutingCorrection, PrivacyRequest, History, PortalUser, Notification, PortalSetting
from operations.features import authorized
from views import current_user, login_required, render_template

def lock_workflow():
    if connection.vendor=='postgresql':
        with connection.cursor() as cursor: cursor.execute('SELECT pg_advisory_xact_lock(614031)')

PRIORITIES = ('Critical','High','Medium','Low')

def routing(category, priority, default_hours):
    default = DEPARTMENTS[category]
    rule = RoutingRule.objects.filter(pk=category).first()
    return (rule.department, rule.officer, rule.sla_hours.get(priority, default_hours)) if rule else (default['name'],default['officer'],default_hours)

@login_required('admin')
def settings_page(request):
    u = current_user(request)
    if request.method == 'POST':
        f = request.POST
        if f.get('action') == 'privacy':
            pr = PrivacyRequest.objects.filter(pk=f.get('pk','0') if f.get('pk','').isdigit() else 0,reviewed_at__isnull=True).first()
            note=f.get('note','').strip()
            if not pr or not 10<=len(note)<=1000: return HttpResponse('Invalid review',status=400)
            pr.reviewed_at=timezone.now();pr.note=note;pr.save(update_fields=['reviewed_at','note'])
            db.log(None, 'Admin '+str(u['id']), 'Privacy request reviewed',note=str(pr.pk))
            return redirect('/staff/settings')
        category=f.get('category',''); department=f.get('department','').strip(); officer=f.get('officer','').strip()
        if category not in DEPARTMENTS or not 1<=len(department)<=150 or not 1<=len(officer)<=150: return HttpResponse('Invalid routing rule',status=400)
        try:
            hours={p:int(f[p]) for p in PRIORITIES}
            if not all(1<=v<=720 for v in hours.values()): raise ValueError()
        except (ValueError,KeyError): return HttpResponse('SLA must be 1–720 hours',status=400)
        RoutingRule.objects.update_or_create(category=category,defaults={'department':department,'officer':officer,'sla_hours':hours})
        db.log(None,'Admin '+str(u['id']),'Routing rule changed',note=category)
        return redirect('/staff/settings')
    return render_template(request,'settings_extra.html',categories=list(DEPARTMENTS),rules=RoutingRule.objects.all(),requests=PrivacyRequest.objects.filter(reviewed_at__isnull=True)[:100])

@login_required(('officer','admin'))
def progress(request,cid):
    c=authorized(request,cid); u=current_user(request)
    if not c: return HttpResponse(status=404)
    if request.method=='POST':
        with transaction.atomic():
            lock_workflow()
            c=Complaint.objects.select_for_update().get(pk=cid)
            if not authorized(request,cid): return HttpResponse(status=404)
            f=request.POST; note=f.get('note','').strip(); action=f.get('action','')
            if not 1<=len(note)<=1000 or c.status not in OPEN_STATUSES: return HttpResponse('Invalid update or complaint is not open',status=409)
            if action=='correction':
                # Only administrators may transfer complaints out of an officer's queue.
                category=f.get('category','')
                if u['role']!='admin': return HttpResponse(status=403)
                if category not in DEPARTMENTS or category==c.category: return HttpResponse('Choose a different category',status=400)
                department,officer,hours=routing(category,c.priority,c.base_hours or 24)
                RoutingCorrection.objects.create(complaint_id=cid,actor_id=u['id'],predicted=c.category or '',corrected=category,reason=note)
                c.category=category;c.department=department;c.officer=officer;c.subtype='Officer review required';c.base_hours=hours
                # Keep existing deadline: reassignment is not a deadline extension.
                c.save(update_fields=['category','department','officer','subtype','base_hours'])
                db.notify(category,cid,'Complaint reassigned',f'{cid} was reassigned for review')
                event='Category corrected and reassigned'
            elif action in ('Inspection completed','Repair initiated','Work completed','Delay reason'):
                event=action
            else: return HttpResponse('Invalid action',status=400)
            db.log(cid,u['name'],event,c.status,note)
            db.notify('citizen',cid,event, f'{cid}: {event}',user_id=c.user_id,channels=('app','email'))
        return redirect('/track/'+cid)
    return render_template(request,'progress.html',c=c,categories=list(DEPARTMENTS))

@login_required('citizen')
def appeal(request,cid):
    u=current_user(request)
    with transaction.atomic():
        lock_workflow()
        c=Complaint.objects.select_for_update().filter(pk=cid,user_id=u['id']).first()
        if not c: return JsonResponse({'error':'Not found'},status=404)
        if c.status!='Rejected': return JsonResponse({'error':'Only rejected complaints may be appealed'},status=409)
        reason=request.POST.get('reason','').strip()
        if not 5<=len(reason)<=1000: return JsonResponse({'error':'Enter a reason (5–1000 characters)'},status=400)
        c.status='Reopened';c.reopen_count=(c.reopen_count or 0)+1;c.reminders_sent=0;c.extension_used=0;c.escalation_level=1;c.citizen_confirm=None;c.resolved_at=None;c.window_start=db.now_s();c.updated_at=c.window_start;c.deadline=db.ts(db.now()+timedelta(hours=c.base_hours or 24));c.save()
        db.log(cid,'Citizen','Rejection appealed','Reopened',reason)
        db.notify('admin',cid,'Appeal received',f'{cid}: citizen appealed the rejection')
        db.notify(c.category,cid,'Appeal received',f'{cid}: review required')
    return redirect('/track/'+cid)

@login_required('citizen')
def privacy(request):
    u=current_user(request)
    if request.method=='POST':
        if request.POST.get('confirm')!='yes': return HttpResponse('Confirmation required',status=400)
        with transaction.atomic():
            lock_workflow()
            PrivacyRequest.objects.get_or_create(user_id=u['id'],reviewed_at=None)
        return redirect('/privacy')
    return render_template(request,'privacy.html',requests=PrivacyRequest.objects.filter(user_id=u['id']).order_by('-created_at'))

@login_required('citizen')
def privacy_export(request):
    uid=current_user(request)['id']
    profile=PortalUser.objects.filter(pk=uid).values('id','name','email','mobile','created_at').get()
    complaints=list(Complaint.objects.filter(user_id=uid).values())
    for row in complaints:
        row.pop('similar_ids',None);row.pop('repeat_flag',None);row.pop('submission_key',None)
    data={'profile':profile,'complaints':complaints,'notifications':list(Notification.objects.filter(user_id=uid).values('title','time','complaint_id','message'))}
    response=JsonResponse(data,json_dumps_params={'ensure_ascii':False,'indent':2});response['Content-Disposition']='attachment; filename="civicai-my-data.json"';return response

def help_page(request): return render_template(request,'help.html')

def distance_m(a,b,c,d):
    x,y,z,w=map(math.radians,(a,b,c,d));h=math.sin((z-x)/2)**2+math.cos(x)*math.cos(z)*math.sin((w-y)/2)**2
    return 6371000*2*math.asin(math.sqrt(min(1,h)))

def nearby_links(cid,lat,lng):
    if lat is None or lng is None: return
    c=Complaint.objects.get(pk=cid)
    # Bounded spatial prefilter, same category, exact Haversine distance.
    width=.002/max(.01,math.cos(math.radians(lat)))
    candidates=Complaint.objects.filter(category=c.category,status__in=OPEN_STATUSES,latitude__range=(lat-.002,lat+.002),longitude__range=(max(-180,lng-width),min(180,lng+width))).exclude(pk=cid)[:500]
    ids=[other.pk for other in candidates if distance_m(lat,lng,other.latitude,other.longitude)<=150]
    if ids:
        merged=list(dict.fromkeys(json.loads(c.similar_ids or '[]')+ids));c.similar_ids=json.dumps(merged);c.similar_count=len(merged);c.save(update_fields=['similar_ids','similar_count'])
        db.log(cid,'System','Nearby same-category complaints flagged for review',note=f'{len(ids)} candidate(s) within 150 m; not automatically merged')
