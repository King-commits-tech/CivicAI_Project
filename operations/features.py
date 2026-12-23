"""Private evidence, map, downloadable receipts, and notification services."""
import hashlib, io, secrets
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.files.base import ContentFile
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from operations.models import Complaint, Evidence, Notification, MailDelivery, PortalUser
from views import current_user, login_required, render_template
from core import db


def authorized(request, cid):
    u=current_user(request)
    c=Complaint.objects.filter(pk=cid).first()
    if not u or not c: return None
    if u['id']==c.user_id or u['role']=='admin' or (u['role']=='officer' and u['department']==c.category): return c
    return None


def clean_image(upload):
    if upload.size>5*1024*1024: raise ValueError('Photo exceeds 5 MB')
    try:
        with Image.open(upload) as image:
            if image.format not in ('JPEG','PNG','WEBP') or image.width*image.height>20_000_000: raise ValueError('Unsupported photo')
            image=ImageOps.exif_transpose(image).convert('RGB'); image.thumbnail((1600,1600))
            out=io.BytesIO(); image.save(out,'JPEG',quality=85); return out.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc: raise ValueError('Invalid photo') from exc


def store_evidence(c, uid, blobs):
    for blob in blobs:
        Evidence.objects.create(complaint_id=c, uploader_id=uid, sha256=hashlib.sha256(blob).hexdigest(),file=ContentFile(blob,name=secrets.token_hex(18)+'.jpg'))


@login_required()
def evidence(request,cid):
    c=authorized(request,cid)
    if not c: return HttpResponse(status=404)
    if request.method=='POST':
        uploads=request.FILES.getlist('photo')
        if not uploads or Evidence.objects.filter(complaint_id=cid).count()+len(uploads)>3: return HttpResponse('Maximum three photos per complaint',status=400)
        try: blobs=[clean_image(f) for f in uploads]
        except ValueError as e: return HttpResponse(str(e),status=400)
        store_evidence(cid,current_user(request)['id'],blobs)
        db.log(cid,current_user(request)['name'],'Evidence added')
    return render_template(request,'evidence.html',c=c,photos=Evidence.objects.filter(complaint_id=cid))


@login_required()
def evidence_file(request,pk):
    e=get_object_or_404(Evidence,pk=pk)
    if not authorized(request,e.complaint_id): return HttpResponse(status=404)
    return FileResponse(e.file.open('rb'),content_type='image/jpeg',as_attachment=True,filename='evidence.jpg')


@login_required()
def receipt(request,cid):
    c=authorized(request,cid)
    if not c: return HttpResponse(status=404)
    # ReportLab built-in Latin fonts cannot render Devanagari; HTML print is the multilingual alternative.
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    from xml.sax.saxutils import escape
    buf=io.BytesIO(); styles=getSampleStyleSheet(); story=[Paragraph('CivicAI | Complaint receipt',styles['Title']),Spacer(1,16)]
    fields=[('Tracking ID',c.id),('Department',c.department),('Status',c.status),('Priority',c.priority),('Created (UTC)',c.created_at),('Deadline (UTC; example target)',c.deadline),('Escalation level',c.escalation_level)]
    if current_user(request)['role']!='citizen': fields.extend([('Officer',c.officer),('Reminders',c.reminders_sent),('Contractor',c.contractor or 'Not assigned')])
    for k,v in fields: story.append(Paragraph(escape(f'{k}: {v}'),styles['BodyText'])); story.append(Spacer(1,8))
    story.append(Paragraph('Student prototype. No official government integration. For full address and multilingual timeline, use the authenticated tracking page.',styles['BodyText']))
    import qrcode
    from reportlab.platypus import Image as PDFImage
    qr=io.BytesIO(); qrcode.make(request.build_absolute_uri('/track/'+c.id)).save(qr,format='PNG'); qr.seek(0); story.append(PDFImage(qr,width=100,height=100))
    SimpleDocTemplate(buf,pagesize=A4).build(story); buf.seek(0)
    return FileResponse(buf,as_attachment=True,filename=cid+'.pdf',content_type='application/pdf')


@login_required(('admin','officer'))
def staff_map(request):
    u=current_user(request); qs=Complaint.objects.exclude(latitude=None).exclude(longitude=None)
    if u['role']=='officer': qs=qs.filter(category=u['department'])
    return render_template(request,'staff_map.html',points=list(qs.values('id','latitude','longitude','priority','status')[:500]))


def deliver_mail():
    """Single worker; provider failures are recorded without personal text."""
    for n in Notification.objects.filter(channel='email',user_id__isnull=False).order_by('id').iterator():
        delivery,_=MailDelivery.objects.get_or_create(notification_id=n.id)
        if delivery.sent_at or delivery.attempts>=3: continue
        u=PortalUser.objects.filter(pk=n.user_id).first()
        if not u: continue
        delivery.attempts+=1
        try:
            if send_mail('CivicAI complaint update',f'Complaint {n.complaint_id}: {n.title}. Sign in to CivicAI for details.',settings.DEFAULT_FROM_EMAIL,[u.email])!=1: raise RuntimeError('Provider did not accept message')
            delivery.sent_at=timezone.now(); delivery.error=''
        except Exception as e: delivery.error=type(e).__name__[:100]
        delivery.save()
