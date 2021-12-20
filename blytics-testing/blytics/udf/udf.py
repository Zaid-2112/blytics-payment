import math
import random
import base64
import requests
import json
from blytics_user.models import *
from blytics_account.models import *
from datetime import datetime
from django.contrib.sites.shortcuts import get_current_site
from django.core.cache import cache
from django.db.models import Q
import csv
import requests
from blytics_transaction.models import BSavingBalance,BCurrentBalance,BLinkedBalance,BWalletBalance
import qrcode
from io import BytesIO
from django.core.files import File
from PIL import Image, ImageDraw

def generateOTP():
    digits = "0123456789"
    OTP = ""
    for _ in range(6):
        OTP += digits[math.floor(random.random() * 10)]
    return OTP


def encoder(value: str):
    message = value
    message_bytes = message.encode('ascii')
    base64_bytes = base64.b64encode(message_bytes)
    return base64_bytes


def decoder(value):
    return base64.b64decode(value)


def enc_check(enc1, enc2):
    if type(enc2) == bytes:
        if str(enc2) == str(encoder(enc1)):
            return True
    elif type(enc2) == str:
        if str(enc2) == str(enc1):
            return True
    else:
        return False


def bvn_authenticate(bvn_no,url):
    url = url+"bvn_verify/"
    data = json.dumps({"bvn_no": bvn_no})
    response = requests.post(url, data=data, verify=False)
    data = response.json()
    return data['is_verified']


def check_doc(document,url):
    url=url+"check_doc/"
    data = json.dumps({"doc":document})
    response = requests.post(url, data=data, verify=False)
    data = response.json()
    return data['is_verified']


def session_create(user_id, session_while):
    global user_token, token
    if session_while == "signup":
        token = f"{secrets.token_hex()}{make_password(session_while)}{uuid.uuid4()}"
        user_session_token.objects.create(user_id=user_id, token=token)
    elif session_while == "login":
        token = f"{uuid.uuid4()}{make_password(session_while)}{secrets.token_hex()}"
        try:
            user_session_token.objects.create(user_id=user_id, token=token)
        except Exception as e:
            user_session_token.objects.filter(user_id=user_id).update(token=token)

    return token


def session_destroy(user_id):
    user_basic_info.objects.filter(id=user_id).update(in_session=False)
    user_session_token.objects.filter(user_id=user_id).delete()


def user_permit(bvn_auth):
    user_permission = "Document Verified" if bvn_auth else "Document Verification is in progress"
    return user_permission


def str_lst(string):
    fr_str = string
    s = fr_str.strip('[]')
    s_ = s.split(',')
    res = [sub.replace("'", "").replace(' ', '') for sub in s_]
    return res


def query_to_list(query_val, account_type):
    acc_uuid = []
    acc_no = []
    dict_ = {'acc_no': acc_no, 'acc_uuid': acc_uuid}
    if account_type == 'saving':
        for v in query_val:
            sav_data = SavingAccountConfigure.objects.get(saving_id=v.id)
            if not sav_data.is_expired:
                dict_['acc_no'].append(v.acc_no)
                dict_['acc_uuid'].append(v.acc_uuid)
    elif account_type == "current":
        pass
    return dict_


def check_value(arg1, arg2):
    return True if arg1 <= arg2 else False


def check_user(user_data):
    not_valid = True
    if user_data.in_session:
        return not_valid, f"{user_data.first_name} already logged in"
    user_block_data = UserBlock.objects.filter(user_id=user_data.id)
    if user_block_data.exists():
        if user_block_data.is_block:
            time_diff = datetime_difference(datetime.today(), user_block_data.block_time)
            if round(time_diff.total_seconds() / 3600) <= 24:
                return not_valid, f'Can login after {24 + round(time_diff.total_seconds() / 3600)} hrs.'
        UserBlock.objects.filter(user_id=user_data.id).delete()
    return False, ''


def datetime_difference(date1, date2):
    return date2 - date1


def authenticate_user(user_id, user_token):
    try:
        user = user_session_token.objects.get(user_id=user_id)
        user_auth = user_basic_info.objects.get(id=user_id)
        return True if int(user.user_id) == int(user_id) and user.token == user_token else False, user_auth.is_primary, user_auth.is_local
    except:
        return False, False, False


def check_device_authenticate(user_id, device_data):
    data_pre = user_phone_detail.objects.get(user_id=user_id).device_data


def get_profile(user_id):
    verified_list = []
    data = {}
    try:
        user_basic_data = user_basic_info.objects.get(id=user_id)
        phone_detail = user_phone_detail.objects.get(user_id=user_id)
        verified_list.append(user_basic_data.email_verified)
        verified_list.append(phone_detail.mob_verified)
        wallet_uuid = BWallet.objects.get(user_id=user_id).wallet_uuid
        data = {"user_id": user_id,  'first_name': user_basic_data.first_name,
                "last_name": user_basic_data.last_name, "dob": user_basic_data.dob,"country_code":phone_detail.country_code,"mob_no": phone_detail.mob_no, "country": user_basic_data.country,
                "state": user_basic_data.state,
                'pincode': user_basic_data.pin_code, "mob_verified": phone_detail.mob_verified,
                "email": "" if user_basic_data.email == "null" or user_basic_data.email == "" or user_basic_data.email == None else user_basic_data.email, "email_verified": user_basic_data.email_verified,
                'address': user_basic_data.address,
                "wallet_uuid": wallet_uuid}
        try:
            user_bvn = user_verification.objects.get(user_id=user_id)
            data['bvn'] = str(user_bvn.bvn_number)
            data['bvn_verified'] = user_bvn.bvn_verified
            data['doc_verified'] = user_bvn.doc_verified
        except Exception as e:
            user_bvn = ""
            data['bvn'] = user_bvn
            data['bvn_verified'] = ""
            data['doc_verified'] = ""
            data['bvn_verified'] = False
            data['doc_verified'] = False
        verified_list.append(data['bvn_verified'])
        verified_list.append(data['doc_verified'])
        try:
            data['security_question'] = UserSecurityQuestion.objects.get(user_id=user_basic_data.id).que_data
            i = 0
            for data_ in data['security_question']:
                data['security_question'][i]["ques"] = SecurityQuestion.objects.get(id=data_["ques"]).question
                i += 1
            data['SQ'] = True
        except:
            user_security_question = []
            data['security_question'] = user_security_question
            data['SQ'] = False
        verified_list.append(data['SQ'])
        profile_status = get_profile_status(verified_list)
        data['profile_status'] = profile_status
        return data
    except Exception as e:
        return {"user_id": e}


def get_profile_status(data: list):
    i = 0
    for data_ in data:
        if data_ is True:
            i += 1
    return (i / len(data)) * 100


def acc_data(acc_uuid):
    try:
        acc_data_send = {"data": f"No data found with this uuid {acc_uuid}"}
        if acc_uuid.startswith("BSAV"):
            bsaving_ac = SavingAccount.objects.get(acc_uuid=acc_uuid)
            bsaving_configure = SavingAccountConfigure.objects.get(saving_id=bsaving_ac.id)
            try:
                tracker_data = SavingTracker.objects.get(saving_acc_id=bsaving_ac.id)
                tracker_info = TrackerInfo.objects.get(saving_tracker_id=tracker_data.id)
                tracker_info_ = {'start_date': tracker_data.start_date, 'complete_date': tracker_data.complete_date,
                                 'targeted_amount': tracker_data.targeted_amount,
                                 'target_achieved': tracker_data.target_achieved,
                                 'saving_basis': tracker_data.saving_basis, 'goal-achieved': tracker_info.goal_achieved}
            except:
                tracker_info_ = {'not_set': "Tracker Not Set"}
            acc_data_send = {"acc_id":bsaving_ac.id,"acc_no": bsaving_ac.acc_no, "acc_uuid": bsaving_ac.acc_uuid,
                             'purpose': bsaving_ac.acc_purpose, "default": bsaving_ac.is_default,
                             'withdraw_date': bsaving_ac.withdraw_date, 'active': bsaving_configure.is_active,
                             'deactivate_at': bsaving_configure.deactivate_at, 'tracker_info': tracker_info_}

        elif acc_uuid.startswith("BCUR"):
            bcurrent_ac = CurrentAccount.objects.get(acc_uuid=acc_uuid)
            bcurrent_configure = CurrentAccountConfigure.objects.get(current_id=bcurrent_ac.id)
            acc_data_send = {"acc_id":bcurrent_ac.id,"acc_no": bcurrent_ac.acc_no, "acc_uuid": bcurrent_ac.acc_uuid,
                             "default": bcurrent_ac.is_default,
                             'active': bcurrent_configure.is_active}

        elif acc_uuid.startswith("BLIN"):
            blinked_ac = LinkedAccount.objects.get(acc_uuid=acc_uuid)
            blinked_configure = LinkedAccountConfigure.objects.get(linked_id=blinked_ac.id)
            created_for = user_basic_info.objects.get(id=blinked_ac.created_for)
            relation = blinked_ac.related.relation
            acc_data_send = {'created_for': f"{created_for.first_name} {created_for.last_name}", "relation": relation,"acc_id": blinked_ac.id, "acc_no": blinked_ac.acc_no, "acc_uuid":blinked_ac.acc_uuid,
                             'active': blinked_configure.is_active, 'days': blinked_configure.accessible_days,
                             'withdrawl_limit': 0 if blinked_configure.withdrawal_limit == "null" or blinked_configure.withdrawal_limit == None  else blinked_configure.withdrawal_limit
                             }
        elif acc_uuid.startswith('BWAL'):
            bwal_account = BWallet.objects.get(wallet_uuid=acc_uuid)
            bwal_configure = BWalletConfigure.objects.get(wallet_id=bwal_account.id)
            acc_data_send = {"acc_id":bwal_account.id, "acc_no": bwal_account.wallet_id, 'active': bwal_configure.is_active,"uuid":acc_uuid}
        return acc_data_send
    except Exception as e:
        return {'error': e}


def get_user_account(user_id, acc_type):
    acc_data_ = []
    try:
        if acc_type.lower() == 'saving':
            query_val = SavingAccount.objects.filter(user_id=user_id)
            for v in query_val:
                bsav_data = SavingAccountConfigure.objects.get(saving_id=v.id)
                if not bsav_data.is_expire:
                    acc_data_.append(acc_data(v.acc_uuid))
        elif acc_type.lower() == 'current':
            query_val = CurrentAccount.objects.filter(user_id=user_id)
            for v in query_val:
                bcur_data = CurrentAccountConfigure.objects.get(current_id=v.id)
                if not bcur_data.is_expire:
                    acc_data_.append(acc_data(v.acc_uuid))
        elif acc_type.lower() == 'linked':
            query_val = LinkedAccount.objects.filter(Q(created_by_id=user_id) | Q(created_for_id=user_id))
            for v in query_val:
                blin_data = LinkedAccountConfigure.objects.get(linked_id=v.id)
                if not blin_data.is_expire:
                    acc_data_.append(acc_data(v.acc_uuid))
        elif acc_type.lower() == "wallet":
            wallet_data = BWallet.objects.get(user_id=user_id)
            acc_data_.append(acc_data(wallet_data.wallet_uuid))
        return acc_data_
    except:
        return acc_data_


def custom_error(error: dict):
    error_list = []
    for k, v in error.items():
        if type(v) == dict:
            for ke, va in v.items():
                if "with" in va[0]:
                    custom_ = va[0].split('with')
                    custom_ = custom_[1]
                    if "mob no" in custom_:
                        error_list.append(custom_.replace("mob no", "mobile no"))
                    else:
                        error_list.append(custom_)
                else:
                    error_list.append(va)
        else:
            if "with" in v[0]:
                custom_ = v[0].split('with')
                custom_ =custom_[1]
                error_list.append(custom_)
            else:
                error_list.append(v)
    return error_list


def check_limit(data: dict):
    try:
        user_id = data.get("user_id")
        linked_limit = LinkedAccountLimit.objects.get(primary_user_id=user_id)
        limit_remain = linked_limit.max_limit - linked_limit.limit_reached
        if limit_remain != 0 and limit_remain <0:
            return True
        return False, "Limit Reached", settings.ERROR_LIMIT_EXCEED
    except:
        return False, "Plan Not Purchased", settings.ERROR_NOT_EXIST


def human_format(num):
    magnitude = 0
    while abs(num) >= 1000:
        magnitude += 1
        num /= 1000.0
    return '%.2f %s' % (num, ['', 'K', 'M', 'G', 'T', 'P', 'E', 'Z', 'Y'][magnitude])