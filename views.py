import os, json
from functools import wraps
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.middleware.csrf import get_token
from django.contrib.auth.hashers import make_password, check_password
from django.contrib import messages
from django.core.cache import cache
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlencode
from django.utils.crypto import salted_hmac
def auth_version(value): return salted_hmac("civicai-session",value).hexdigest()

def jsonify(data=None, **kw):
    return JsonResponse(data if data is not None else kw, safe=False, json_dumps_params={"ensure_ascii":False})
def url_for(name, **kw):
    nxt=kw.pop("next", None)
    url=reverse(name, kwargs=kw or None)
    return url + ("?"+urlencode({"next":nxt}) if nxt else "")
def render_template(request, name, **kw):
    return render(request,name,{"request":request, **inject(request), **kw})
def flash(request, message, category):
    messages.error(request,message)
from ai.training_data import DEPARTMENTS
from core import db
from core import chatbot
from core.seed import seed
from core.services import (analytics, citizen_confirm, run_escalation, submit_feedback, update_status, OPEN_STATUSES)

DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"

def health(request):
    return jsonify(status="ok")

def ready(request):
    from django.db import connection
    try:
        with connection.cursor() as cursor: cursor.execute("SELECT 1")
        db.query("SELECT 1")
    except Exception:
        return jsonify(status="unavailable"), 503
    return jsonify(status="ready")

# ------------------------------------------------------------------ auth helpers
def current_user(request):
    if getattr(request,'portal_bearer',None) is not None:
        return db.query('SELECT * FROM users WHERE id=?',(request.portal_bearer.pk,),one=True)
    uid = request.session.get("user_id")
    u = db.query("SELECT * FROM users WHERE id=?", (uid,), one=True) if uid else None
    if u and request.session.get('auth_version') != auth_version(u['password_hash']):
        request.session.flush(); return None
    return u


def login_required(role=None):
    def deco(f):
        @wraps(f)
        def wrapper(request, *a, **kw):
            u = current_user(request)
            if not u:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "login required"}), 401
                return redirect(url_for("login", next=request.path))
            if role and u["role"] not in (role if isinstance(role, tuple) else (role,)):
                if request.path.startswith("/api/"):
                    return jsonify({"error": "not allowed"}), 403
                return redirect(url_for("home"))
            return f(request, *a, **kw)
        return wrapper
    return deco


def inject(request):
    return {"me": current_user(request), "departments": DEPARTMENTS, "csrf_token": get_token(request), "demo_mode": DEMO_MODE}


# ------------------------------------------------------------------ pages
def home(request):
    stats = db.query("SELECT COUNT(*) n, SUM(CASE WHEN status IN ('Resolved','Closed') THEN 1 ELSE 0 END) r FROM complaints", one=True)
    return render_template(request, "home.html", stats=stats)


def login(request):
    if request.method == "POST":
        email=request.POST.get("email", "").strip().lower()[:254]
        key="login:"+request.META.get("REMOTE_ADDR", "unknown")
        if cache.get(key,0)>=15: return HttpResponse("Try again later",status=429)
        cache.set(key,cache.get(key,0)+1,600)
        u = db.query("SELECT * FROM users WHERE lower(email)=lower(?)", (email,), one=True)
        if u and check_password(request.POST.get("password", ""), u["password_hash"]):
            request.session.flush()
            if u['role']=='citizen' and u['email_verified'] is False:
                from operations.authflow import issue
                from operations.models import PortalUser
                if not issue(request,PortalUser.objects.get(pk=u['id']),'registration'):
                    return HttpResponse('Verification unavailable. Check email configuration or retry later.',status=503)
                return redirect('/register/verify')
            if u['role'] in ('officer','admin') and not DEMO_MODE:
                from operations.authflow import issue
                from operations.models import PortalUser
                if not issue(request,PortalUser.objects.get(pk=u['id']),'staff'):
                    return HttpResponse('Verification unavailable. Check mail configuration or wait before retrying.',status=503)
                return redirect('/staff/verify')
            request.session["user_id"] = u["id"]
            request.session['auth_version'] = auth_version(u['password_hash'])
            nxt = request.GET.get("next")
            if u["role"] in ("officer", "admin"):
                return redirect(url_for("admin"))
            return redirect(nxt if nxt and nxt.startswith("/") and url_has_allowed_host_and_scheme(nxt, allowed_hosts=set()) else url_for("chat"))
        flash(request, "Wrong e-mail or password.", "error")
    return render_template(request, "login.html")


def register(request):
    if request.method == "POST":
        f = request.POST
        try:
            validate_email(f.get('email',''))
            if f.get("consent") != "yes": raise ValidationError("Consent required")
            if not 1 <= len(f.get('name','').strip()) <= 100 or len(f.get('email',''))>254 or len(f.get('password',''))>128: raise ValidationError('Invalid input')
        except ValidationError:
            return HttpResponse('Invalid registration details',status=400)
        if len(f.get("password", "")) < 10:
            flash(request, "Password must be at least 10 characters.", "error")
        elif not f.get("mobile", "").strip().isdigit() or len(f.get("mobile", "").strip()) != 10:
            flash(request, "Please enter a valid 10-digit mobile number.", "error")
        elif db.query("SELECT 1 FROM users WHERE lower(email)=lower(?)", (f["email"].strip().lower(),), one=True):
            flash(request, "This e-mail is already registered. Please login.", "error")
        else:
            from operations.models import PortalUser
            from operations.authflow import issue
            from django.utils import timezone
            from django.db import IntegrityError, transaction
            try:
                with transaction.atomic():
                    user=PortalUser.objects.create(name=f['name'].strip(),email=f['email'].strip().lower(),mobile=f['mobile'].strip(),password_hash=make_password(f['password']),role='citizen',email_verified=False,consent_at=timezone.now(),created_at=db.now_s())
            except IntegrityError:
                return HttpResponse('Account already exists. Please login.',status=409)
            request.session.flush()
            if not issue(request,user,'registration'):
                return HttpResponse('Account created. Login to retry email verification when email is available.',status=503)
            return redirect('/register/verify')
    return render_template(request, "register.html")


def forgot(request):
    from operations.authflow import recovery
    return recovery(request)


def logout(request):
    request.session.flush()
    return redirect(url_for("home"))


@login_required("citizen")
def chat(request):
    return render_template(request, "chat.html")


@login_required("citizen")
def my_complaints(request):
    from django.core.paginator import Paginator
    from django.db.models import Q
    from operations.models import Complaint
    qs=Complaint.objects.filter(user_id=current_user(request)['id']).order_by('-created_at','id')
    search=request.GET.get('q','')[:200]; status=request.GET.get('status','')[:50]
    if search: qs=qs.filter(Q(id__icontains=search)|Q(description__icontains=search)|Q(location__icontains=search))
    if status: qs=qs.filter(status=status)
    page=Paginator(qs,25).get_page(request.GET.get('page'))
    return render_template(request,'my.html',rows=page.object_list,page=page,search=search,status=status)



def track(request, cid=None):
    cid = (cid or request.GET.get("id") or "").strip().upper()
    return render_template(request, "track.html", cid=cid)


@login_required(("officer", "admin"))
def admin(request):
    return render_template(request, "admin.html")


@login_required(("officer", "admin"))
def report(request, cid):
    c = db.complaint_dict(db.query("SELECT * FROM complaints WHERE id=?", (cid,), one=True))
    if not c:
        return "Not found", 404
    if current_user(request)["role"] == "officer" and c["category"] != current_user(request)["department"]:
        return "Forbidden", 403
    hist = db.query("SELECT * FROM history WHERE complaint_id=? ORDER BY time, id", (cid,))
    citizen = db.query("SELECT name, mobile, email FROM users WHERE id=?", (c["user_id"],), one=True)
    delay = (db.now() - db.parse(c["created_at"]))
    return render_template(request, "report.html", c=c, hist=hist, citizen=citizen, now=db.now_s(),
                           delay_h=round(delay.total_seconds() / 3600, 1))


# ------------------------------------------------------------------ chatbot API
@login_required("citizen")
def api_chat(request):
    message = json.loads(request.body or b"{}").get("message", "")
    if not isinstance(message, str) or len(message) > 2000:
        return jsonify(error="Invalid message"), 400
    return jsonify(chatbot.handle(request.session, message))


@login_required("citizen")
def api_submit(request):
    r = chatbot.submit(request.session, current_user(request))
    if not r:
        return jsonify({"error": "nothing to submit"}), 400
    return jsonify(r)


# ------------------------------------------------------------------ tracking API
def api_track(request, cid):
    c = db.complaint_dict(db.query("SELECT * FROM complaints WHERE id=?", (cid.upper(),), one=True))
    if not c:
        return jsonify({"error": "Complaint not found"}), 404
    u = current_user(request)
    owner = bool(u and u["id"] == c["user_id"])
    staff = bool(u and (u["role"] == "admin" or (u["role"] == "officer" and u["department"] == c["category"])))
    hist = db.query("SELECT time, actor, action, status, note FROM history WHERE complaint_id=? ORDER BY time, id", (c["id"],))
    if not (owner or staff):  # public view hides personal info
        return jsonify(error="Not found"), 404
    if owner: c["similar_ids"] = []; c["repeat_flag"] = "Repeated issue flagged for review" if c.get("repeat_flag") else None
    c["owner"] = owner
    c["now"] = db.now_s()
    return jsonify({"complaint": c, "history": hist})


@login_required("citizen")
def api_feedback(request, cid):
    c = db.query("SELECT user_id FROM complaints WHERE id=?", (cid,), one=True)
    if not c or c["user_id"] != current_user(request)["id"]:
        return jsonify({"error": "not allowed"}), 403
    rating = json.loads(request.body or b"{}").get("rating")
    if type(rating) is not int or not 1 <= rating <= 5 or not isinstance(json.loads(request.body or b"{}").get("text", ""), str) or len(json.loads(request.body or b"{}").get("text", ""))>2000:
        return jsonify(error="Invalid feedback"), 400
    ev = submit_feedback(cid, rating, json.loads(request.body or b"{}").get("text", ""))
    if ev is None:
        return jsonify({"error": "Feedback can be given only after the complaint is resolved"}), 400
    return jsonify(ev)


@login_required("citizen")
def api_confirm(request, cid):
    c = db.query("SELECT user_id FROM complaints WHERE id=?", (cid,), one=True)
    if not c or c["user_id"] != current_user(request)["id"]:
        return jsonify({"error": "not allowed"}), 403
    return jsonify({"ok": citizen_confirm(cid, bool(json.loads(request.body or b"{}").get("still_unresolved")))})


# ------------------------------------------------------------------ notifications
@login_required()
def api_notifications(request):
    u = current_user(request)
    if u["role"] == "citizen":
        rows = db.query("SELECT * FROM notifications WHERE user_id=? AND channel='app' ORDER BY time DESC, id DESC LIMIT 30", (u["id"],))
    elif u["role"] == "admin":
        rows = db.query("SELECT * FROM notifications WHERE target='admin' ORDER BY time DESC, id DESC LIMIT 40")
    else:
        rows = db.query("SELECT * FROM notifications WHERE target=? ORDER BY time DESC, id DESC LIMIT 40", (u["department"],))
    unread = sum(1 for r in rows if not r["is_read"])
    return jsonify({"items": rows, "unread": unread})


@login_required()
def api_notifications_read(request):
    u = current_user(request)
    if u["role"] == "citizen":
        db.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (u["id"],))
    elif u["role"] == "admin":
        db.execute("UPDATE notifications SET is_read=1 WHERE target='admin'")
    else:
        db.execute("UPDATE notifications SET is_read=1 WHERE target=?", (u["department"],))
    return jsonify({"ok": True})


# ------------------------------------------------------------------ admin API
@login_required(("officer", "admin"))
def api_admin_complaints(request):
    u = current_user(request)
    sql, params = "SELECT * FROM complaints", []
    where = []
    if u["role"] == "officer":
        where.append("category=?")
        params.append(u["department"])
    f = request.GET
    if f.get("status") == "open":
        where.append("status IN (%s)" % ",".join("?" * len(OPEN_STATUSES)))
        params += list(OPEN_STATUSES)
    elif f.get("status") == "escalated":
        where.append("escalation_level > 0")
    elif f.get("status"):
        where.append("status=?")
        params.append(f["status"])
    if f.get("category"):
        where.append("category=?")
        params.append(f["category"])
    if f.get("q"):
        where.append("(id LIKE ? OR description LIKE ? OR location LIKE ?)")
        params += ["%" + f["q"] + "%"] * 3
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY CASE priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, created_at DESC"
    try: page=max(1,min(100000,int(f.get('page',1))))
    except ValueError: return jsonify(error='Invalid page'),400
    rows = [db.complaint_dict(r) for r in db.query(sql+' LIMIT ? OFFSET ?', params+[26,(page-1)*25])]
    return jsonify({"items": rows[:25], "now": db.now_s(),"page":page,"has_next":len(rows)>25})


@login_required(("officer", "admin"))
def api_admin_update(request, cid):
    u = current_user(request)
    c = db.query("SELECT category FROM complaints WHERE id=?", (cid,), one=True)
    if not c:
        return jsonify({"error": "not found"}), 404
    if u["role"] == "officer" and c["category"] != u["department"]:
        return jsonify({"error": "This complaint belongs to another department"}), 403
    d = json.loads(request.body or b"{}")
    if any(not isinstance(d.get(k,""),str) or len(d.get(k,""))>2000 for k in ("remarks","contractor")):
        return jsonify(error="Invalid remarks or contractor"),400
    if d.get("status") not in ("Under Review", "Action Initiated", "Resolved", "Rejected"):
        return jsonify({"error": "invalid status"}), 400
    from django.db import connection
    if connection.vendor=='postgresql':
        with connection.cursor() as cursor: cursor.execute('SELECT pg_advisory_xact_lock(614031)')
    current = db.query("SELECT status FROM complaints WHERE id=?", (cid,), one=True)["status"]
    allowed = {"Assigned": {"Under Review", "Action Initiated", "Rejected"}, "Under Review": {"Action Initiated", "Resolved", "Rejected"}, "Action Initiated": {"Resolved", "Rejected"}, "Reopened": {"Under Review", "Action Initiated", "Resolved"}, "Escalated": {"Under Review", "Action Initiated", "Resolved"}}
    if d["status"] not in allowed.get(current, set()):
        return jsonify(error="Illegal status transition"), 409
    if d["status"] == "Rejected" and not d.get("remarks", "").strip():
        return jsonify(error="Rejection requires a reason"), 400
    update_status(cid, d["status"], d.get("remarks", "").strip(), d.get("contractor", "").strip(), u["name"])
    return jsonify({"ok": True})


@login_required(("officer", "admin"))
def api_analytics(request):
    return jsonify(analytics()) if current_user(request)["role"] == "admin" else (jsonify(error="not allowed"), 403)


@login_required("admin")
def api_timewarp(request):
    if not DEMO_MODE:
        return jsonify(error="Demo mode only"), 403
    try: hours = float(json.loads(request.body or b"{}").get("hours", 6))
    except (TypeError, ValueError): return jsonify(error="Invalid hours"),400
    if json.loads(request.body or b"{}").get("reset"):
        db.execute("DELETE FROM settings WHERE key='time_offset'")
    else:
        db.add_offset_hours(max(0.0, min(hours, 24 * 30)))
    events = run_escalation()
    return jsonify({"clock": db.now_s(), "offset_hours": db.get_offset_hours(), "events": events})


def transparency(request):
    rows = db.query("SELECT department, COUNT(*) AS total, SUM(CASE WHEN status IN ('Resolved','Closed') THEN 1 ELSE 0 END) AS resolved FROM complaints GROUP BY department")
    return render_template(request, "transparency.html", rows=rows)

@login_required("citizen")
def wizard(request):
    if request.method == "GET":
        return render_template(request, "wizard.html", submission_key=__import__("secrets").token_hex(16))
    from core.services import create_complaint
    f = request.POST
    text = f.get("description", "").strip()
    if any(len(f.get(k,""))>200 for k in ("house","street","area","ward","city","district","state","landmark")): return HttpResponse("Address field too long",status=400)
    address = ", ".join(f.get(k, "").strip() for k in ("house", "street", "area", "ward", "city", "district", "state", "landmark") if f.get(k, "").strip())
    if not text or len(text)>2000 or not all(f.get(k, "").strip() for k in ("ward", "city", "district", "state")):
        return "Please enter description and state, district, city and ward.", 400
    try:
        lat = float(f["lat"]) if f.get("lat") else None
        lng = float(f["lng"]) if f.get("lng") else None
        if (lat is None) != (lng is None) or (lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180)):
            raise ValueError()
    except ValueError:
        return "Invalid coordinates", 400
    from operations.features import clean_image, store_evidence
    from operations.models import Complaint
    from django.db import connection
    import secrets
    key=f.get('submission_key','')
    if not key or len(key)>64: return HttpResponse('Invalid submission key',status=400)
    key=str(current_user(request)['id'])+':'+key
    if connection.vendor=='postgresql':
        with connection.cursor() as cursor: cursor.execute('SELECT pg_advisory_xact_lock(614031)')
    existing=Complaint.objects.filter(submission_key=key).first()
    if existing: return redirect(url_for('track',cid=existing.id))
    uploads=request.FILES.getlist('photo')
    if len(uploads)>3: return HttpResponse('Maximum three photos',status=400)
    try: blobs=[clean_image(upload) for upload in uploads]
    except ValueError as exc: return HttpResponse(str(exc),status=400)
    cid, _ = create_complaint(current_user(request), text, address, None)
    Complaint.objects.filter(pk=cid).update(submission_key=key)
    store_evidence(cid,current_user(request)['id'],blobs)
    db.execute("UPDATE complaints SET latitude=?, longitude=?, location_source=? WHERE id=?", (lat,lng,("gps" if f.get("location_source")=="gps" else "map_pin") if lat is not None else "manual",cid))
    from operations.workflow import nearby_links
    nearby_links(cid,lat,lng)
    db.execute("DELETE FROM settings WHERE key=?", (f"draft:{current_user(request)['id']}",))
    return redirect(url_for("track",cid=cid))

