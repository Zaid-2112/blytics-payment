import json
import requests
from django.conf import settings
from blytics_user.models import UserNotification,user_phone_detail


def send_notification(data:dict):
    title = data.get("title")
    message = data.get("message")
    token = data.get("token")
    user_id = data.get("user_id")
    device_data = user_phone_detail.objects.get(user_id=user_id, device_token=token)
    device_type = device_data.device_data.get("device_model")

    url = "https://fcm.googleapis.com/fcm/send"
    header = settings.FIRE_BASE_HEADER
    if device_type.lower().startswith("iphone"):
        data = json.dumps({"notification": {
            "title": title, "body": message
                }, "to": token})
    else:
        data = json.dumps({"data": {"title": title, "message": message}, "to": token})
    response = requests.request("POST", url, headers=header, data=data)
    UserNotification.objects.create(title=title, message=message, status="sent", user_id=user_id)
