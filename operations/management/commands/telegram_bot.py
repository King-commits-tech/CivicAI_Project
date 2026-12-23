"""Optional Telegram assistance; no private complaint data crosses this channel."""
import os,json,time,urllib.request,urllib.parse
from django.core.management.base import BaseCommand, CommandError
from ai.engine import detect_language
from core.services import CLASSIFIER
class Command(BaseCommand):
    help='Run optional Telegram bot. Use authenticated website to submit or track complaints.'
    def handle(self,*args,**opts):
        token=os.getenv('TELEGRAM_BOT_TOKEN'); portal=os.getenv('PUBLIC_BASE_URL')
        if not token or not portal or not portal.startswith('https://'): raise CommandError('Set TELEGRAM_BOT_TOKEN and HTTPS PUBLIC_BASE_URL')
        def call(method,data):
            req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=urllib.parse.urlencode(data).encode())
            with urllib.request.urlopen(req,timeout=35) as r: return json.load(r)['result']
        offset=0
        while True:
            try:
                for update in call('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':'["message"]'}):
                    offset=update['update_id']+1; msg=update.get('message',{}); chat=msg.get('chat',{})
                    if chat.get('type')!='private': continue
                    text=msg.get('text','')[:2000]
                    if not text or text.startswith('/') or 'CIV-' in text.upper(): reply='Open the secure portal to file or track a complaint: '+portal+'\nDo not send personal data here.'
                    else:
                        result=CLASSIFIER.predict(text); reply='Suggested category (advisory): '+str(result['category'])+'\nReview and submit securely: '+portal+'/wizard'
                    call('sendMessage',{'chat_id':chat['id'],'text':reply})
            except Exception: self.stderr.write('Telegram temporarily unavailable'); time.sleep(10)
