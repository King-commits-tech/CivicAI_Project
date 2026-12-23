from django.db import models

class PortalUser(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.TextField()
    email = models.CharField(max_length=254, unique=True)
    mobile = models.TextField(null=True, blank=True)
    password_hash = models.TextField()
    email_verified = models.BooleanField(null=True, default=None)
    consent_at = models.DateTimeField(null=True, blank=True)
    role = models.TextField(default='citizen', db_default='citizen')
    department = models.TextField(null=True, blank=True)
    created_at = models.TextField(null=True, blank=True, db_index=True)
    class Meta:
        db_table = 'users'


class Complaint(models.Model):
    id = models.CharField(primary_key=True, max_length=100)
    user_id = models.IntegerField(null=True, blank=True, db_index=True)
    description = models.TextField()
    language = models.TextField(null=True, blank=True)
    location = models.TextField(null=True, blank=True)
    duration_hours = models.IntegerField(null=True, blank=True)
    category = models.TextField(null=True, blank=True, db_index=True)
    subtype = models.TextField(null=True, blank=True)
    department = models.TextField(null=True, blank=True)
    officer = models.TextField(null=True, blank=True)
    confidence = models.FloatField(null=True, blank=True)
    keywords = models.TextField(null=True, blank=True)
    severity = models.IntegerField(null=True, blank=True)
    priority = models.TextField(null=True, blank=True)
    severity_breakdown = models.TextField(null=True, blank=True)
    status = models.TextField(null=True, blank=True, db_index=True)
    created_at = models.TextField(null=True, blank=True, db_index=True)
    updated_at = models.TextField(null=True, blank=True)
    window_start = models.TextField(null=True, blank=True)
    deadline = models.TextField(null=True, blank=True, db_index=True)
    base_hours = models.IntegerField(null=True, blank=True)
    reminders_sent = models.IntegerField(null=True, blank=True, default=0, db_default=0)
    extension_used = models.IntegerField(null=True, blank=True, default=0, db_default=0)
    escalation_level = models.IntegerField(null=True, blank=True, default=0, db_default=0)
    citizen_confirm = models.TextField(null=True, blank=True)
    similar_count = models.IntegerField(null=True, blank=True, default=0, db_default=0)
    similar_ids = models.TextField(null=True, blank=True)
    repeat_flag = models.TextField(null=True, blank=True)
    contractor = models.TextField(null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    resolved_at = models.TextField(null=True, blank=True)
    rating = models.IntegerField(null=True, blank=True)
    feedback = models.TextField(null=True, blank=True)
    reopen_count = models.IntegerField(null=True, blank=True, default=0, db_default=0)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    location_source = models.TextField(null=True, blank=True)
    submission_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
    class Meta:
        db_table = 'complaints'


class History(models.Model):
    id = models.BigAutoField(primary_key=True)
    complaint_id = models.TextField(null=True, blank=True, db_index=True)
    time = models.TextField(null=True, blank=True)
    actor = models.TextField(null=True, blank=True)
    action = models.TextField(null=True, blank=True)
    status = models.TextField(null=True, blank=True, db_index=True)
    note = models.TextField(null=True, blank=True)
    class Meta:
        db_table = 'history'


class Notification(models.Model):
    id = models.BigAutoField(primary_key=True)
    user_id = models.IntegerField(null=True, blank=True, db_index=True)
    target = models.TextField(null=True, blank=True)
    complaint_id = models.TextField(null=True, blank=True, db_index=True)
    channel = models.TextField(null=True, blank=True)
    title = models.TextField(null=True, blank=True)
    message = models.TextField(null=True, blank=True)
    time = models.TextField(null=True, blank=True)
    is_read = models.IntegerField(null=True, blank=True, default=0, db_default=0, db_index=True)
    class Meta:
        db_table = 'notifications'


class PortalSetting(models.Model):
    key = models.CharField(primary_key=True, max_length=100)
    value = models.TextField(null=True, blank=True)
    class Meta:
        db_table = 'settings'


class Evidence(models.Model):
    id = models.BigAutoField(primary_key=True)
    complaint_id = models.CharField(max_length=100, db_index=True)
    uploader_id = models.BigIntegerField()
    file = models.FileField(upload_to="evidence/")
    sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)


class MailDelivery(models.Model):
    id = models.BigAutoField(primary_key=True)
    notification_id = models.BigIntegerField(unique=True)
    attempts = models.IntegerField(default=0)
    sent_at = models.DateTimeField(null=True)
    error = models.CharField(max_length=100, blank=True, default="")


class RoutingRule(models.Model):
    category = models.CharField(max_length=100, primary_key=True)
    department = models.CharField(max_length=150)
    officer = models.CharField(max_length=150)
    sla_hours = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)


class RoutingCorrection(models.Model):
    complaint_id = models.CharField(max_length=100, db_index=True)
    actor_id = models.BigIntegerField()
    predicted = models.CharField(max_length=100)
    corrected = models.CharField(max_length=100)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class PrivacyRequest(models.Model):
    user_id = models.BigIntegerField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    note = models.TextField(blank=True)
