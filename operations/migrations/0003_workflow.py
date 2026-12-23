from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('operations', '0002_cache')]
    operations = [
        migrations.CreateModel(name='RoutingRule',fields=[('category',models.CharField(max_length=100,primary_key=True,serialize=False)),('department',models.CharField(max_length=150)),('officer',models.CharField(max_length=150)),('sla_hours',models.JSONField(default=dict)),('updated_at',models.DateTimeField(auto_now=True))]),
        migrations.CreateModel(name='RoutingCorrection',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('complaint_id',models.CharField(max_length=100,db_index=True)),('actor_id',models.BigIntegerField()),('predicted',models.CharField(max_length=100)),('corrected',models.CharField(max_length=100)),('reason',models.TextField()),('created_at',models.DateTimeField(auto_now_add=True))]),
        migrations.CreateModel(name='PrivacyRequest',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('user_id',models.BigIntegerField(db_index=True)),('created_at',models.DateTimeField(auto_now_add=True)),('reviewed_at',models.DateTimeField(null=True,blank=True)),('note',models.TextField(blank=True))]),
    ]
