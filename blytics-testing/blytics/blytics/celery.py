import os
from celery import Celery,shared_task
from celery.schedules import crontab


os.environ.setdefault('DJANGO_SETTINGS_MODULE','blytics.settings')

app = Celery('blytics')

app.config_from_object('django.conf:settings',namespace = 'CELERY')

app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')


CELERY_BEAT_SCHEDULE = {
 'send-summary-every-hour': {
       'task': 'summary',
       'schedule': 01.0,
       'args': ("We don’t need any",),
    },
    'send-notification-on-friday-afternoon': {
         'task': 'my_app.tasks.send_notification',
         'schedule': crontab(hour=16, day_of_week=5),
        },
}


@shared_task()
def summary():
    print('asd')