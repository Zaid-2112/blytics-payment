from django.test import TestCase
import requests
import json
from django.test import Client
import base64
from datetime import datetime

def encoder(value: str):
    message = value
    message_bytes = message.encode('ascii')
    base64_bytes = base64.b64encode(message_bytes)
    print(base64_bytes.decode("utf-8"))
    return base64_bytes.decode("utf-8")


url_signup = 'http://192.168.29.44:3000/user/sign_up/'
url_login = 'http://127.0.0.1:8000/user/log-in/'
bvn_url = "http://127.0.0.1:8000/user/register-bvn"

time_init = datetime.now()
def create_user(r):
    for i in range(r):
        user_data = json.dumps({
            "first_name": f"first_{i}",
            "last_name": f"last_{i}",
            "email": f"user{i}@email.com",
            "dob": "1998-10-09",
            "address": "Detailed address",
            "pincode":i,
            "password": "1234",
            "country_code": f"+9{i}",
            "user_phone": {
                "mob_no": 9290628823 + i,
                "mob_verified": "True",
                "device_token": "yuyy",
                "device_data": {
                    "version": "11",
                    "api_level": "30",
                    "device_id": "RD1A.201105.003.C1",
                    "fingerprint": "google/redfin/redfin:11/RD1A.201105.003.C1/6886399:user/release-keys",
                    "device_model": "Xiaomi Redmi 4A"
                },
                "country_code": "+91"
            }
        })
        response = requests.post(url_signup, data=user_data)
        print(response)
        print(datetime.now() - time_init)


create_user(100)


def login():
    data = json.dumps({"user": "1234557023",
                       "password": "1235"})

    response = requests.get(url_login, data=data)
    print(response)


# login()

def user_bvn(r):
    for i in range(r):
        data = {"user_id": i,
                "user_bvn": 123456789098 + i}
        response = requests.post(bvn_url, data)
        print(response)

# user_bvn(10)
