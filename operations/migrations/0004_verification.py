from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('operations','0003_workflow')]
    operations=[migrations.AddField(model_name='portaluser',name='email_verified',field=models.BooleanField(null=True,default=None)),migrations.AddField(model_name='portaluser',name='consent_at',field=models.DateTimeField(null=True,blank=True))]
