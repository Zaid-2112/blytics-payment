import json
from operator import itemgetter
from django.conf import settings
from django.contrib.sites.shortcuts import get_current_site
from django.http.response import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from udf.udf import authenticate_user, datetime_difference
from rest_framework.parsers import JSONParser
from django.contrib.auth.hashers import check_password
from .udf_txn import *
from blytics_user.models import user_basic_info, user_verification, user_phone_detail
from blytics_account.models import SavingAccount, CurrentAccount, BWallet, LinkedAccount
import requests
import logging
from udf.create_file import *
from .serializers import *
from blytics_account.models import LinkedAccountLimit
from .generate_pdf import *
import os
from udf.udf import *


@csrf_exempt
def check_t_pin(request):
    try:
        b_account = ""
        if request.method == 'POST':
            data = JSONParser().parse(request)
            user_id = data['user_id']
            user_token = data['user_token']
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                buuid_sender = data['uuid']
                tpin = data['tpin']
                if buuid_sender.startswith('BSAV'):
                    b_account = SavingAccount.objects.get(acc_uuid=buuid_sender, user_id=user_id)
                elif buuid_sender.startswith('BCUR'):
                    b_account = CurrentAccount.objects.get(acc_uuid=buuid_sender, user_id=user_id)
                elif buuid_sender.startswith('BWAL'):
                    b_account = BWallet.objects.get(wallet_uuid=buuid_sender, user_id=user_id)
                elif buuid_sender.startswith('BLIN'):
                    b_account = LinkedAccount.objects.get(acc_uuid=buuid_sender, user_id=user_id)
                else:
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST})
                if check_password(tpin, b_account.tpin):
                    return JsonResponse(
                        {"status": settings.SUCCESS, "message": "TPIN matched", "data": {"verified": True}})
                return JsonResponse(
                    {"status": settings.FAILED, "error_code": settings.ERROR_VALUE_NOT_MATCH, "message": "Invalid TPIN",
                     "data": {"verified": False}})
            return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                             "message": f"Not a valid request {request.method}"})
    except Exception as e:
        # logging.error({"exception": e})
        return JsonResponse(
            {'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


@csrf_exempt
def internal_transaction(request):
    try:
        txn_init = datetime.now()
        data = JSONParser().parse(request)
        user_id = data['user_id']
        user_token = data['user_token']
        tpin_verified = data.get("tpin_verified")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if tpin_verified:
                if request.method == 'POST':
                    uuid = data.get("Buuid_send")
                    if not uuid.startswith("BLIN"):
                        txn_data = ""
                        user_info = user_basic_info.objects.get(id=user_id)
                        user_mobile_data = user_phone_detail.objects.get(user_id=user_id)
                        try:
                            user_verification_info = user_verification.objects.get(user_id=user_id)
                        except:
                            user_verification_info = ""
                        amount = int(data['amount'])
                        if amount == 0:
                            return JsonResponse(
                                {"data": settings.FAILED, "message": [f"Amount Should be more than {amount}"],
                                 "error_code": settings.ERROR_INVALID_DATA})
                        if user_info.email_verified:
                            if user_verification_info != "":
                                if user_verification_info.bvn_verified:
                                    Buuid_send, amount, user_receive, txn_detail, amount_sent_to, message, message_, i, chargeable = \
                                    data['Buuid_send'], int(data['amount']), data[
                                        'user_receive'], {}, 1, [], "", 1, data.get("chargeable")
                                    user_receive_phone_no = [user_receive.get("receive_phone_no") for user_receive in
                                                             user_receive]
                                    if str(user_mobile_data.mob_no) in user_receive_phone_no:
                                        return JsonResponse(
                                            {"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                             "message": ["Self Transaction not allowed from here"]})
                                    for user_receive_data in user_receive:
                                        user_receive_response = check_recepient([user_receive_data])
                                        txn_detail["amount"] = amount
                                        balance_response = balance_check(Buuid_send, amount, chargeable, user_id)
                                        withdraw_date = balance_response.withdraw_date
                                        print(withdraw_date, "djkfs")
                                        nmc
                                        if txn_init < withdraw_date:
                                            amount = in_charge(user_id, amount,  Buuid_send)
                                            InternalTransactions.objects.create(
                                                user_id=user_id,
                                                charged_amount=amount,
                                                acc_uuid=Buuid_send,
                                                in_charged_date=txn_init)

                                        print(balance_response[1], "")
                                        if balance_response[0]:
                                            url = f"http://{get_current_site(request)}/transaction/init_transaction"
                                            txn_init = requests.post(url, data=json.dumps(txn_detail), verify=False,
                                                                     headers={
                                                                         "Authorization": "BEARER" + settings.FLUTTERWAVE_SECRET_KEY})
                                            txn_response = txn_init.json()
                                            if txn_response['status'].lower() == "success":
                                                if user_receive_response[0]:
                                                    user_receive_response[1]["amount"] = amount
                                                    user_receive_response[1][
                                                        "user_sent"] = f"{user_info.first_name} {user_info.last_name}"
                                                    txn_response = credit_recepient(user_receive_response[1])
                                                    if txn_response[0]:
                                                        if Buuid_send.startswith("BSAV"):
                                                            charged_amount = 0
                                                            if chargeable:
                                                                charged_amount = 10
                                                                userCharges.objects.create(
                                                                    charged_for="Saving Transaction before maturity.",
                                                                    charged_amount=charged_amount, user_id=user_id)
                                                                send_notification({"title": "Amount Credited",
                                                                                   "message": f"{charged_amount} NGN charged for txn before maturity.",
                                                                                   "token": user_mobile_data.device_token,
                                                                                   "user_id": user_id})
                                                            BSavingBalance.objects.filter(
                                                                id=balance_response[1]).update(
                                                                balance=F('balance') - (amount + charged_amount))
                                                        elif Buuid_send.startswith("BCUR"):
                                                            if balance_response[2]:

                                                                try:
                                                                    if len(user_receive) == 1 or i == len(user_receive):
                                                                        saving_acc = SavingAccount.objects.get(
                                                                            is_default=True,
                                                                            user_id=user_id)
                                                                        amount_round_off = 10 - (amount % 10)
                                                                        if amount_round_off <= 5 and amount_round_off > 0:
                                                                            amount = amount + amount_round_off
                                                                            BSavingBalance.objects.filter(
                                                                                user_id=user_id,
                                                                                saving_id=saving_acc.id).update(
                                                                                balance=F("balance") + amount_round_off)
                                                                            send_notification(
                                                                                {"title": "Amount Credited",
                                                                                 "message": f"Round off {amount_round_off} NGN added  to Saving Account ",
                                                                                 "token": user_mobile_data.device_token,
                                                                                 "user_id": user_id})
                                                                except:
                                                                    print("Invalid")
                                                            BCurrentBalance.objects.filter(
                                                                id=balance_response[1]).update(
                                                                balance=F('balance') - amount)
                                                        elif Buuid_send.startswith("BWAL"):
                                                            BWalletBalance.objects.filter(
                                                                id=balance_response[1]).update(
                                                                balance=F('balance') - amount)
                                                        else:
                                                            return JsonResponse({"status": settings.FAILED,
                                                                                 "error_code": settings.ERROR_INVALID_DATA,
                                                                                 "message": ["Given Credential is "
                                                                                             "incorrect"]})

                                                        txn_data = InternalTransactions.objects.create(
                                                            txn_amount=amount,
                                                            txn_status="Success",
                                                            user_sent_id=user_id,
                                                            uuid_sent=Buuid_send,
                                                            user_received_id=
                                                            txn_response[1],
                                                            uuid_received=
                                                            txn_response[2],
                                                            txn_init=txn_init)
                                                        message_ = f"Amount sent to {amount_sent_to} person"
                                                        if amount_sent_to == 1:
                                                            message_ = f"Amount sent Successfully"
                                                        amount_sent_to += 1
                                                        send_notification({"title": "Amount Debitted",
                                                                           "message": f"{amount} NGN Sent Successsfully  ",
                                                                           "token": user_mobile_data.device_token,
                                                                           "user_id": user_id})
                                                    else:
                                                        message.append(txn_response[3])
                                                        print()
                                            elif txn_response['status'].lower() == "failed":
                                                send_notification({"title": "Transaction Failed",
                                                                   "message": f"Unable to transact money",
                                                                   "token": user_mobile_data.device_token,
                                                                   "user_id": user_id})
                                                txn_data = InternalTransactions.objects.create(txn_amount=amount,
                                                                                               txn_status="Failed",
                                                                                               user_sent_id=user_id,
                                                                                               uuid_sent=Buuid_send,
                                                                                               user_received_id=
                                                                                               txn_response[1],
                                                                                               uuid_received=
                                                                                               txn_response[2],
                                                                                               txn_init=txn_init)
                                                populate_internal_txn_file(txn_data)
                                                message.append(txn_response[3])
                                        else:
                                            txn_data = InternalTransactions.objects.create(txn_amount=amount,
                                                                                           txn_status="Failed",
                                                                                           user_sent_id=user_id,
                                                                                           uuid_sent=Buuid_send,
                                                                                           user_received_id=
                                                                                           user_receive_response[1][
                                                                                               "user_id"],
                                                                                           uuid_received=
                                                                                           user_receive_response[1][
                                                                                               "receive_uuid"],
                                                                                           txn_init=txn_init)
                                            message.append(balance_response[1])
                                            populate_internal_txn_file(txn_data)
                                    message.append(message_)
                                    i += 1
                                    if len(message) >= 2:
                                        status = settings.FAILED
                                        error_code = settings.ERROR_INVALID_DATA
                                    else:
                                        status = settings.SUCCESS
                                        message = message
                                        error_code = ""
                                    populate_user_log({"user_id": user_id, "action": f"Sent Money"})
                                    return JsonResponse(
                                        {"status": status, "error_code": error_code, "message": message})
                                return JsonResponse(
                                    {"status": settings.FAILED, "error_code": settings.ERROR_NOT_AUTHORIZED,
                                     "message": ["Can't initiate transaction \n BVN not verified. "]})
                            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_AUTHORIZED,
                                                 "message": ["Can't initiate transaction \n BVN not registered. "]})
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_AUTHORIZED,
                                             "message": ["Can't initiate transaction \n Email not verified. "]})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                         "message": "Transaction can be done via card for linked account"})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                     "message": [f"Not a valid request {request.method}"]})
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_USER_NOT_AUTHENTICATED,
                                 "message": ["TPIN not verified"]})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_USER_NOT_AUTHENTICATED,
                             'message': ['User is not Authenticated']})
    except Exception as e:
        # logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN,
                             'message': [f'Unknown error \n {e}']})


@csrf_exempt
def self_transaction(request):
    try:
        txn_init_time = datetime.now()
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get('user_token')
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                uuid_receive = data.get("uuid_receive")
                uuid_send = data.get("uuid_send")
                amount = int(data.get("amount"))
                chargeable = data.get("chargeable")
                if uuid_receive == uuid_send:
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                         "message": "Debit and credit from same is not allowed"})
                check_balance = balance_check(uuid_send, amount, chargeable, user_id)
                if check_balance[0]:
                    txn_detail = {"amount": amount}
                    url = f"http://{get_current_site(request)}/transaction/init_transaction"
                    txn_init = requests.post(url, data=json.dumps(txn_detail), verify=False, headers={
                        "Authorization": "BEARER" + settings.FLUTTERWAVE_SECRET_KEY})
                    txn_response = txn_init.json()
                    if txn_response["status"].lower() == "success":
                        account_detail = acc_data(uuid_receive)
                        amount_credit = credit_recepient(
                            {"acc_id": account_detail.get("acc_id"), "user_id": user_id, "receive_uuid": uuid_receive})
                        if amount_credit[0]:
                            debit_amount_response = debit_amount(
                                {"user_id": user_id, "account_uuid": uuid_send, "chargeable": chargeable})
                            InternalTransactions.objects.create(txn_amount=amount, txn_status=debit_amount_response[1],
                                                                user_sent_id=user_id,
                                                                uuid_sent=uuid_send, user_received_id=user_id,
                                                                uuid_received=uuid_receive, txn_init=txn_init_time)
                            status = settings.FAILED
                            error_code = settings.ERROR_LIMIT_EXCEED
                            if debit_amount_response[0]:
                                status = settings.SUCCESS
                                error_code = ""
                                user_mobile_data = user_phone_detail.objects.get(user_id=user_id)
                                send_notification({"title": f"Transaction {debit_amount_response[1]}",
                                                   "message": f"Unable to transact money",
                                                   "token": user_mobile_data.device_token,
                                                   "user_id": user_id})
                            return JsonResponse(
                                {"status": status, "error_code": error_code, "message": debit_amount_response[1]})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_AUTHORIZED,
                                         "message": txn_response["message"]})
                return JsonResponse(
                    {"status": settings.FAILED, "error_code": settings.ERROR_LIMIT_EXCEED, "message": check_balance[1]})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": [f"Not a valid request {request.method}"]})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        # logging.error({"exception": e})
        return JsonResponse(
            {'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


@csrf_exempt
def external_transaction(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                pass
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse(
            {"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def identify_transaction(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                acc_uuid = data["user_uuid"]
                user_balance_check = check_transaction({"user_id": user_id, "acc_uuid": acc_uuid})
                balance_available = get_balance(user_id, acc_uuid)
                txn_detail = user_balance_check[1] + user_balance_check[2]
                txn_detail = sorted(txn_detail, key=itemgetter('date'), reverse=True)
                return JsonResponse({"status": settings.SUCCESS,
                                     "data": {"balance_available": balance_available, "currency": "NGN",
                                              "txn_detail": txn_detail}})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse(
            {"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def receive_txn_via_bank(request):
    try:
        if request.method == "POST":
            txn_init = datetime.now()
            data = JSONParser().parse(request)
            user_id = user_basic_info.objects.get(mob_no=data["contact_no"]).id
            data_send = {"receive_id": user_id, "acc_no": data["acc_no"], "amount": data["txn_amount"],
                         "name": data["Euser"]["name"]}
            recepient_response = check_recepient_acc(data_send)
            if recepient_response[0]:
                external_txn = ExternalTransactions.objects.create(txn_amount=data["txn_amount"],
                                                                   txn_status=data["txn_status"].lower(),
                                                                   txn_id=data["txn_token"], Euser=data["Euser"],
                                                                   txn_type="Credit", txn_via=data["txn_via"],
                                                                   Buser_id=user_id,
                                                                   Buuid=data["uuid"], txn_init=txn_init)
                populate_external_txn_file(external_txn)
                return JsonResponse({"status": settings.SUCCESS, "message": f"Txn completed", "data": {}})
            return JsonResponse({"status": settings.FAILED, "message": f"Given credentials are wrong", "data": {}})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                             "message": f"Not a valid request {request.method}"})
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Key error {e}"})


@csrf_exempt
def send_money_bank(request):
    try:
        txn_init = datetime.now()
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                url = f"http://{get_current_site(request)}/transaction/authenticate_bank_account"
                euser = data.get("Euser")
                response = requests.post(url=url, data=json.dumps(euser))
                response = json.loads(response.text)
                user_uuid = data.get("uuid")
                amount = int(data.get("amount"))
                chargeable = data.get("chargeable")
                user_send_data = balance_check(user_uuid, amount, chargeable, user_id)
                withdraw_date = user_send_data.withdraw_date
                if txn_init < withdraw_date:
                    amount = in_charge(user_id, amount, user_uuid)
                    External_Charges.objects.create(
                        user_id=user_id,
                        charged_amount=amount,
                        acc_uuid=user_uuid,
                        ex_charged_date=txn_init)
                Euser = response.get("data").get("data").get("data")
                if Euser["accountnumber"] != "null" and Euser["accountname"] != "null":
                    if user_send_data[0]:
                        if user_uuid.startswith("BWAL"):
                            BWalletBalance.objects.filter(id=user_send_data[1], user_id=user_id).update(
                                balance=F("balance") - amount)
                        elif user_uuid.startswith("BSAV"):
                            BSavingBalance.objects.filter(id=user_send_data[1], user_id=user_id).update(
                                balance=F("balance") - amount)
                        elif user_uuid.startswith("BCUR"):
                            BCurrentBalance.objects.filter(id=user_send_data[1], user_id=user_id).update(
                                balance=F("balance") - amount)
                        external_txn = ExternalTransactions.objects.create(txn_amount=amount,
                                                                           txn_status="success",
                                                                           Euser=Euser,
                                                                           txn_type="Debit", txn_via="bank",
                                                                           Buser_id=user_id,
                                                                           Buuid=user_uuid, txn_init=txn_init)
                        populate_external_txn_file(external_txn)
                        return JsonResponse({"status": settings.SUCCESS, "message": "Transaction Successful"})
                    external_txn = ExternalTransactions.objects.create(txn_amount=amount,
                                                                       txn_status="failed",
                                                                       Euser=Euser,
                                                                       txn_type="Debit", txn_via="bank",
                                                                       Buser_id=user_id,
                                                                       Buuid=user_uuid, txn_init=txn_init)
                    populate_external_txn_file(external_txn)
                    return JsonResponse({"status": settings.FAILED, "message": user_send_data[1]})
                external_txn = ExternalTransactions.objects.create(txn_amount=amount,
                                                                   txn_status="failed",
                                                                   Euser=Euser,
                                                                   txn_type="Debit", txn_via="bank",
                                                                   Buser_id=user_id,
                                                                   Buuid=user_uuid, txn_init=txn_init)
                populate_external_txn_file(external_txn)
                return JsonResponse({"status": settings.FAILED, "message": "Given Bank detail might be wrong"})

            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Key error {e}"})


@csrf_exempt
def txn_filter(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            account_no = ""
            if request.method == "POST":
                month = data.get("month") if data.get("month") is not None else ""
                status = data.get("status") if data.get("status") is not None else ""
                txn_type = data.get("type") if data.get("type") is not None else ""
                transact_user_id = data.get("transact_user_id") if data.get("transact_user_id") is not None else ""
                account = data.get("account") if data.get("account") is not None else ""
                bank = data.get("bank") if data.get("bank") is not None else ""
                uuid = data.get("uuid") if data.get("uuid") is not None else ""
                page = data.get("page")
                offset = data.get("offset")
                reverse = data.get("reverse")
                frequent_payee = data.get("frequent_payee") if data.get("frequent_payee") is not None or "" else "False"
                if reverse == "" or reverse is None:
                    reverse = 0
                sort_by = data.get("sort_by")
                if sort_by == "" or sort_by == "null" or sort_by == None:
                    sort_by = "date"
                if page == "" or page == "null" or page == None:
                    page = 1
                if offset == "" or offset == "null" or offset == None:
                    offset = 5
                txn_list_internal = []
                txn_list_external = []
                txn_list = []
                if (
                        month == "" and status == "" and txn_type == "" and account == "" and bank == "" and uuid == "" and transact_user_id == "") or (
                        month == "all" and status == "all" and txn_type == "all" and account == "all" and bank == "all" and uuid == "all" and transact_user_id == "all"):
                    all_txn = get_all_txn({"user_id": user_id})
                    txn_list.extend(txn_user_detail(
                        {"user_id": user_id, "txn_list": list(all_txn[0]), "current_url": get_current_site(request)}))
                    txn_list.extend(txn_user_detail(
                        {"user_id": user_id, "txn_list": list(all_txn[1]), "current_url": get_current_site(request)}))
                    txn_list_ = txn_list

                    data_ = txn_list_
                    if frequent_payee.lower() == "true":
                        txn_list_ = get_frequent_payee(data_[0])
                    if page != 0:
                        txn_list_ = pagination(txn_list=txn_list_, page=page, offset=offset)
                        data_ = {"total_txn": txn_list_["total_data"], "account_no": account_no,
                                 "data_remaining": txn_list_["data_remaining"], "txn_list": txn_list_["final_list"]}
                    return JsonResponse({"status": settings.SUCCESS, "data": data_})
                if month != "" and month != "all" and month is not None:
                    month_txn = filter_txn_month({"user_id": user_id, "month": int(month)})
                    txn_list_internal.append(set(month_txn[0]))
                    txn_list_external.append(set(month_txn[1]))
                if status != "" and status != "all" and status is not None:
                    status_txn = filter_txn_status({"user_id": user_id, "txn_status": status})
                    txn_list_internal.append(set(status_txn[0]))
                    txn_list_external.append(set(status_txn[1]))
                if txn_type != "" and txn_type != "all" and txn_type is not None:
                    type_txn = filter_txn_type({"user_id": user_id, "txn_type": txn_type})
                    txn_list_internal.append(set(type_txn[0]))
                    txn_list_external.append(set(type_txn[1]))
                if account != "" and account != "all" and account is not None:
                    account_txn = filter_txn_account_type({"user_id": user_id, "account": account})
                    internal_txn = account_txn[0]
                    external_txn = account_txn[1]
                    for i in range(0, len(internal_txn)):
                        if internal_txn[i].exists():
                            txn_list_internal.append(set(internal_txn[i]))
                    for i in range(0, len(external_txn)):
                        if external_txn[i].exists():
                            txn_list_external.append(set(external_txn[i]))
                if uuid != "" and uuid != "all" and uuid is not None:
                    account_data = get_account_detail({"user_id": user_id, "uuid": uuid})
                    if account_data == []:
                        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                             "message": f"Not a valid UUID {uuid}"})
                    try:
                        account_no = account_data.acc_no
                    except:
                        account_no = account_data.wallet_id
                    uuid_txn = filter_txn_uuid({"user_id": user_id, "acc_uuid": uuid})
                    txn_list_internal.append(set(uuid_txn[0]))
                    txn_list_external.append(set(uuid_txn[1]))
                if bank != "" and bank != "all" and bank is not None:
                    transact_bank = filter_txn_bank({"user_id": user_id, "bank_type": bank})
                    if bank == "internal":
                        txn_list_internal.append(set(transact_bank[0]))
                    elif bank == "external":
                        txn_list_external.append(set(transact_bank[0]))

                if transact_user_id != "" and transact_user_id != "all" and transact_user_id is not None:
                    transact_user = filter_txn_transact_user_id({"transact_user_id": transact_user_id})
                    txn_list_internal.append(set(transact_user[0]))
                if txn_list_internal != [] and bank != "external":
                    txn_list.extend(set.intersection(*txn_list_internal))
                if txn_list_external != [] and bank != "internal" and transact_user_id == "" and transact_user_id == "all" and transact_user_id is None:
                    txn_list.extend(set.intersection(*txn_list_external))
                final_list = []
                final_list.extend(txn_user_detail(
                    {"user_id": user_id, "txn_list": txn_list, "uuid": uuid, "current_url": get_current_site(request)}))
                total_charges = human_format(final_list.pop(3))
                amount_sent = human_format(final_list.pop(2))
                amount_receive = human_format(final_list.pop(1))
                if frequent_payee.lower() == "true":
                    final_list = get_frequent_payee(final_list[0])
                if page != 0:
                    txn_detail = pagination(txn_list=final_list, page=page, offset=offset)
                    data_ = {"total_txn": txn_detail["total_data"], "account_no": account_no,
                             "data_remaining": txn_detail["data_remaining"],
                             "txn_list": txn_detail["final_list"]}
                    if transact_user_id != "" and transact_user_id != "all" and transact_user_id is not None:
                        data_["amount_sent"] = amount_sent
                        data_["amount_receive"] = amount_receive
                        data_["total_charges"] = total_charges
                    return JsonResponse({"status": settings.SUCCESS,
                                         "data": data_})
                return JsonResponse({"status": settings.SUCCESS,
                                     "data": txn_list})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Key error {e}"})


@csrf_exempt
def link_account_service(request):
    try:
        date = datetime.now()
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                subscription_plan = data.get("subscription_plan")
                charged_amount = 0
                amount = int(data.get("amount"))
                chargeable = data.get("chargeable") if data.get("chargeable") is not None else False
                link_charge = data.get("link_charge") if data.get("link_charge") is not None else False
                uuid = data.get("uuid")
                sender_link = balance_check(uuid, amount, chargeable, user_id)
                if sender_link[0]:
                    linked_account_detail = LinkedAccountLimit.objects.filter(primary_user_id=user_id,
                                                                              populate_on=datetime.now())
                    user_mobile_data = user_phone_detail.objects.get(user_id=user_id)
                    account = ""
                    if uuid.startswith("BSAV"):
                        if chargeable:
                            charged_amount = 10
                            External_Charges.objects.create(user_id=user_id, charged_amount=amount, acc_uuid=uuid, ex_charged_date=date)
                            send_notification({"title": "Amount Credited",
                                               "message": f"{charged_amount} NGN charged for txn before maturity.",
                                               "token": user_mobile_data.device_token,
                                               "user_id": user_id})
                        BSavingBalance.objects.filter(id=sender_link[1]).update(
                            balance=F('balance') - (amount + charged_amount))
                        account = "saving"
                    elif uuid.startswith("BCUR"):
                        BCurrentBalance.objects.filter(id=sender_link[1]).update(
                            balance=F('balance') - amount)
                        account = "current"
                    elif uuid.startswith("BWAL"):
                        BWalletBalance.objects.filter(id=sender_link[1]).update(
                            balance=F('balance') - amount)
                        account = "wallet"
                    if linked_account_detail.exists():
                        linked_account_detail.update(max_limit=F("max_limit") + 1)
                        linked_account_detail = linked_account_detail[0]
                    else:
                        linked_account_detail = LinkedAccountLimit.objects.create(max_limit=1, primary_user_id=user_id)
                    send_notification({"title": "Amount Credited",
                                       "message": f"{amount} NGN charged to create linked account from {account} account.",
                                       "token": user_mobile_data.device_token,
                                       "user_id": user_id})
                    External_Charges.objects.create(charged_for="Charged to create linked account.",
                                               charged_amount=amount, user_id=user_id)
                    return JsonResponse({"status": settings.SUCCESS, "message": "Linked User Limit Added"})
                return JsonResponse(
                    {"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": sender_link[1]})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Key error {e}"})


# Todo  For future pesrpective

@csrf_exempt
def schedule_payment(request):
    user_plan_data = JSONParser().parse(request)
    user_id = user_plan_data["user_id"]
    user_token = user_plan_data["user_token"]
    user_authenticate = authenticate_user(user_id, user_token)
    if user_authenticate[0]:
        if request.method == "POST":
            user_info = user_basic_info.objects.get(id=user_id)
            url = "https://api.ravepay.co/v3/payment-plans"
            headers = settings.FLUTTER_PLAN_HEADER
            data = json.dumps(
                {"amount": user_plan_data["amount"], "name": f"{user_info.first_name} {user_info.last_name}",
                 "interval": user_plan_data["interval"], "duration": user_plan_data["duration"]})
            response = requests.request(request.method, url, data=data, headers=headers)
            response_dict = json.loads(response.text)
            if response_dict != {} and response_dict["status"].lower() == "success":
                return JsonResponse({"status": settings.SUCCESS, "message": response_dict["message"],
                                     "data": {}})
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN,
                                 "message": response_dict["message"]})
        elif request.method == "PUT":
            url = "https://api.flutterwave.com/v3/payment-plans"
            date_from = user_plan_data["date_from"]
            date_to = user_plan_data["date_to"]
            page = user_plan_data["page"]
            amount = user_plan_data["amount"]
            currency = user_plan_data["currency"]
            interval = user_plan_data["interval"]
            status = user_plan_data["status"]
            data = json.dumps(
                {"from": date_from, "to": date_to, "page": int(page), "amount": amount, "currency": currency,
                 "interval": interval, "status": status})
            response = requests.request("GET", url, headers=settings.FLUTTER_PLAN_HEADER, data=data)
            response_dict = json.loads(response.text)
            if response_dict != {} and response_dict["status"].lower() == "success":
                return JsonResponse({"status": settings.SUCCESS,
                                     "data": {"page_info": response_dict["meta"]["page_info"],
                                              "scheduled_list": response_dict["data"]}})
            return JsonResponse({"status": settings.FAILED, "message": response_dict["message"],
                                 "data": {}})
        elif request.method == "PATCH":
            pass


@csrf_exempt
def transaction_pdf(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                url = f"http://{get_current_site(request)}/transaction/txn-filter"
                header = {"Content-type": "application/json"}
                data = json.dumps({"user_id": user_id, "user_token": user_token, "reverse": 0, "page": 0})
                response = requests.request("POST", url=url, data=data, headers=header)
                pdf_data = {}
                file_data = json.loads(response.text)
                data_list = []
                for data in file_data["data"][0]:
                    data_list.append([data['txn_id'], data['user_name'], data['amount'], data['type'], data['date']])
                pdf_data['file_head'] = ["txn-Id", "Beneficiary", "Amount", "Type", "Date"]
                pdf_data['file_title'] = "Transaction Detail"
                pdf_data['file_data'] = data_list
                pdf_data["user_id"] = user_id
                pdf_path = generatepdf(pdf_data)
                pdf_url = f"http://{get_current_site(request)}/{pdf_path}"
                return JsonResponse({"data": pdf_url})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})


@csrf_exempt
def request_money(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                requested_amount = data.get("requested_amount")
                requested_to_user = data.get("requested_to_user")
                requested_status = data.get("requested_status")
                request_money_data = RequestMoneySerializer(data=data)
                if len(requested_to_user) > 2:
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                         "message": "Maximum  request per time 2"})
                if request_money_data.is_valid():
                    for requested_to in requested_to_user:
                        user_requested_to = requested_to["requested_to"]
                        request_money_data.save(requested_by_user_id=user_id, requested_to_user_id=user_requested_to)
                        user_requested_to_mobile = user_phone_detail.objects.get(user_id=user_requested_to)
                        user_requested_money = user_basic_info.objects.get(id=user_id)
                        send_notification({"title": "Amount Requested",
                                           "message": f"{requested_amount} NGN requested by {user_requested_money.first_name} {user_requested_money.last_name}",
                                           "token": user_requested_to_mobile.device_token,
                                           "user_id": user_requested_to})
                    return JsonResponse(
                        {"status": settings.SUCCESS, "message": "Request Sent Successfully", "data": {}})
                return JsonResponse({"status": settings.FAILED, "message": request_money_data.errors, "data": {}})

            elif request.method == "PUT":
                request_money_id = data.get("request_id")
                requested_by_user = data.get("requested_by_user")
                requested_status = data.get("requested_status")
                RequestMoney.objects.filter(id=request_money_id, requested_by_user_id=requested_by_user,
                                            requested_to_user_id=user_id).filter(requested_status=requested_status,
                                                                                 requested_axn_date_time=datetime.now())
                contact_no = ""
                message = "Declined Successfully"
                if requested_status == 1:
                    user_requested_by_mobile = user_phone_detail.objects.get(user_id=requested_by_user)
                    contact_no = user_requested_by_mobile.mob_no
                    message = ""
                return JsonResponse(
                    {"status": settings.SUCCESS, "message": message, "data": {"contact_no": contact_no}})
            elif request.method == "PATCH":
                request_money = RequestMoney.objects.filter(requested_to_user_id=user_id, requested_status=0)
                requested_list = []
                for request_data in request_money:
                    request_dict = {}
                    requested_user = user_basic_info.objects.get(id=request_data.requested_by_user_id)
                    request_dict["request_id"] = request_data.id
                    request_dict["requested_amount"] = request_data.requested_amount
                    request_dict["requested_by_user_id"] = request_data.requested_by_user_id
                    request_dict["request_by_user_name"] = f"{requested_user.first_name} {requested_user.last_name}"
                    requested_list.append(request_dict)
                return JsonResponse({"status": settings.SUCCESS, "data": requested_list})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})


@csrf_exempt
def my_qrcode(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        update_qr = data.get("update_qr")
        current_url = f"http://{get_current_site(request)}"
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                try:
                    myqr = MyQRcode.objects.get(user_id=user_id)
                    if update_qr:
                        try:
                            qrpath_del = os.path.join(settings.BASE_DIR, f"media/{myqr.qrcode}")
                            os.remove(qrpath_del)
                        except:
                            print("path not found")
                        myqr.delete()
                        myqr = MyQRcode.objects.create(user_id=user_id)
                    uuid_ = myqr.qrcodeuuid
                    qr_data = json.loads(base64.b64decode(uuid_).decode("ascii"))

                except:
                    myqr = MyQRcode.objects.create(user_id=user_id)
                return JsonResponse(
                    {"status": settings.SUCCESS, "data": {"qrcode": f"{current_url}/media/{myqr.qrcode}"}})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})


@csrf_exempt
def add_bank(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                bank_data = data.get("bank_data")
                linked_bank = UserBankRelation.objects.filter(user_id=user_id, account_detail__accountnumber=bank_data[
                    "recipientaccount"])
                if linked_bank.exists():
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_EXIST,
                                         "message": "Bank Account already added"})
                url = f"http://{get_current_site(request)}/transaction/authenticate_bank_account"
                response = requests.post(url=url, data=json.dumps(bank_data))
                response = json.loads(response.text)
                if response.get("status").lower() == "success":
                    account_detail = response.get("data").get("data").get("data")
                    if account_detail["accountnumber"] != "null" and account_detail["accountname"] != "null":
                        user_bank_relation = UserBankRelation.objects.create(account_detail=account_detail,
                                                                             user_id=user_id,
                                                                             bank_code=bank_data["destbankcode"])
                        bank_data = user_bank_relation.account_detail
                        account_number = bank_data.get("accountnumber")
                        bank_code = user_bank_relation.bank_code
                        name = bank_data.get("accountname")
                        return JsonResponse({"status": settings.SUCCESS,
                                             "data": {"recipientaccount": account_number, "bank_code": bank_code,
                                                      "name": name}})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                     "message": "Invalid Account Detail"})
            if request.method == "PUT":
                user_linked_bank = UserBankRelation.objects.filter(user_id=user_id)
                bank_detail = [
                    {"recipientaccount": user_bank.account_detail["accountnumber"], "bank_code": user_bank.bank_code,
                     "name": user_bank.account_detail["accountname"]} for user_bank in user_linked_bank]
                return JsonResponse({"status": settings.SUCCESS, "data": {"bank_account_list": bank_detail}})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})


@csrf_exempt
def fetch_account_balance(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                acc_uuid = data.get("acc_uuid")
                if acc_uuid != None and acc_uuid != "":
                    acc_balance = fetch_balance({"acc_uuid": acc_uuid, "user_id": user_id})
                    if type(acc_balance) != str:
                        acc_balance = human_format(acc_balance)
                        return JsonResponse({"status": settings.SUCCESS, "data": {"balance": acc_balance}})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                         "message": 'Data not valid'})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                     "message": "Account UUID not send"})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})


def fetch_internal_charges(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            user_uuid = data["user_uuid"]
            account_data = SavingAccount.objects.filter(user_id=user_id, acc_uuid=user_uuid)
            config_data = CurrentAccountConfigure.objects.get(saving_id=account_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                charges_data = Internal_Charges.objects.filter(user_id=user_id, acc_uuid=user_uuid)
                return JsonResponse({"status":settings.SUCCES, "data":{"internal_charges": charges_data}})
            return JsonResponse({"status":settings.FAILED, "message": "account deactivated"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})
    
def fetch_external_charges(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            user_uuid = data["user_uuid"]
            account_data = SavingAccount.objects.filter(user_id=user_id, acc_uuid=user_uuid)
            config_data = CurrentAccountConfigure.objects.get(saving_id=account_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                charges_data = External_Charges.objects.filter(user_id=user_id, acc_uuid=user_uuid)
                return JsonResponse({"status":settings.SUCCES, "data":{"internal_charges": charges_data}})
            return JsonResponse({"status":settings.FAILED, "message": "account deactivated"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}"})
    


