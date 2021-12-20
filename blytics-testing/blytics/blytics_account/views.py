from datetime import date
from django.http import JsonResponse
from .serializers import *
from rest_framework.parsers import JSONParser
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import get_object_or_404
from blytics_transaction.models import BSavingBalance,BCurrentBalance,BLinkedBalance,BWalletBalance
import logging
import csv
from fpdf import FPDF
from udf.create_file import *
import datetime

# SAVING ACCOUNT------------------------------------------------------------------------


@csrf_exempt
def create_saving_account(request):
    try:
        saving_account_data = JSONParser().parse(request)
        user_id = saving_account_data['user_id']
        user_token = saving_account_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1] and user_authenticate[2]:
                if request.method == "POST":
                    saving_account_data = SavingAccountSerializer(data=saving_account_data)
                    if saving_account_data.is_valid():
                        if saving_account_data.validated_data['is_default'] is True:
                            SavingAccount.objects.filter(user_id=user_id).update(is_default=False)
                        savings_data = saving_account_data.save(user_id=user_id)
                        # BSavingBalance.objects.create(saving_id = savings_data.id, user_id=user_id)
                        logging.info(f" Saving Account Created successfully for user {user_id}")
                        # send_mail('Account Created', f"Account for {savings_data.acc_purpose} created successfully",
                        #           settings.EMAIL_HOST_USER, (request.session['email'],), fail_silently=False)
                        populate_saving_file({'id': savings_data.id, 'acc_no': savings_data.acc_no, 'uuid': savings_data.acc_uuid, 'purpose': savings_data.acc_purpose,'default': savings_data.is_default, 'activity': 'created', 'populate_on': datetime.datetime.now(), 'user_id': savings_data.user_id})
                        populate_user_log({"user_id": user_id, "action": "Saving Account Created"})
                        return JsonResponse({'status': settings.SUCCESS, "message": 'Account Created Successfully',
                                             'data': {"acc_no": savings_data.acc_no,
                                                      'purpose': savings_data.acc_purpose, 'uuid': savings_data.acc_uuid,'is_default':savings_data.is_default}})
                    return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_DATA,
                                         'message': saving_account_data.errors})
                if request.method == 'PUT':
                    acc_uuid = saving_account_data['acc_uuid']
                    acc_data = get_object_or_404(SavingAccount, acc_uuid=acc_uuid)
                    update_saving_account = UpdateSavingAccount(acc_data, data=saving_account_data)
                    if update_saving_account.is_valid():
                        savings_data = update_saving_account.save()
                        logging.info(f" Saving Account Updated successfully for user {user_id}")
                        populate_saving_file({'id':savings_data.id, 'acc_no':savings_data.acc_no, 'uuid':savings_data.acc_uuid, 'purpose':savings_data.acc_purpose,'default':savings_data.is_default, 'activity': 'updated', 'populate_on':datetime.datetime.now(), 'user_id': savings_data.user_id})
                        populate_user_log({"user_id": user_id, "action": "Saving Account Updated"})
                        return JsonResponse({'status': settings.SUCCESS, "message": "Account updated successfully",
                                             'data': {"uuid": acc_data.acc_uuid, "acc_no": acc_data.acc_no}})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST, "message": f"Not a valid request {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


@csrf_exempt
def savings_tracker_view(request):

    try:
        saving_tracker_data  = JSONParser().parse(request)
        user_id = saving_tracker_data['user_id']
        user_token = saving_tracker_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1] and user_authenticate[2]:
                if request.method == "POST":
                    acc_uuid = saving_tracker_data['acc_uuid']
                    saving_tracker_data = SavingTrackerSerializer(data=saving_tracker_data)
                    with transaction.atomic(durable=True):
                        if saving_tracker_data.is_valid():
                            if check_value(saving_tracker_data.validated_data['start_date'], saving_tracker_data.validated_data['complete_date']):
                                acc_detail = SavingAccount.objects.get(acc_uuid=acc_uuid)
                                track_detail = saving_tracker_data.save(saving_acc_id=acc_detail.id,user_id=acc_detail.user_id)
                                goal_achieve = TrackerInfo.objects.get(saving_tracker_id=track_detail.id).goal_achieved
                                logging.info(f"Saving tracker set for user with uuid {acc_detail.acc_uuid}")
                                populate_user_log({"user_id": user_id, "action": "Saving Tracker Created"})
                                return JsonResponse({'status': settings.SUCCESS,'data': {'acc_uuid': acc_detail.acc_uuid ,'goal_achieve': f"{goal_achieve}%"}})
                            return JsonResponse({'status': settings.FAILED, "message": f"start date {saving_tracker_data.validated_data['start_date']} <= end date {saving_tracker_data.validated_data['complete_date']}"})
                        return JsonResponse({'status': settings.FAILED, 'error_code':settings.ERROR_INVALID_DATA,'message': saving_tracker_data.errors, })
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                     "message": f"Not a valid request {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


@csrf_exempt
def get_user_tracker(request):
    try:
        saving_tracker_data = JSONParser().parse(request)
        user_id = saving_tracker_data['user_id']
        user_token = saving_tracker_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1] and user_authenticate[2]:
                if request.method == "POST":
                    acc_uuid = saving_tracker_data['acc_uuid']
                    acc_detail = SavingAccount.objects.get(acc_uuid=acc_uuid)
                    config_detail = SavingAccountConfigure.objects.get(saving_id=acc_detail.id)
                    try:
                        tracker_detail = SavingTracker.objects.get(saving_acc_id=acc_detail.id)
                        tracker_info_detail = TrackerInfo.objects.get(saving_acc_id=acc_detail.id)
                        tracker_dict = {'start_date': tracker_detail.start_date,"achieved": f"{tracker_info_detail.goal_achieved}%",'days_left': f"{(tracker_detail.complete_date - date.today()).days} days"}
                    except:
                        tracker_dict = {"no target": "No savings to achieve "}
                    acc_dict = {"acc_uuid": acc_detail.acc_uuid, 'acc_no': acc_detail.acc_no,
                                'purpose': acc_detail.acc_purpose,
                                'is_default': acc_detail.is_default,
                                'tracker_dict': tracker_dict}
                    return JsonResponse({'status': settings.SUCCESS, 'data': acc_dict})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                     "message": f"Method is not valid {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


# CURRENT ACCOUNT-------------------------------------------------------------------------------------


@csrf_exempt
def current_account(request):
    try:
        current_account_data = JSONParser().parse(request)
        user_id = current_account_data['user_id']
        user_token = current_account_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1] and user_authenticate[2]:
                if request.method == "POST":
                    current_account_data = CurrentAccountSerializer(data=current_account_data)
                    if current_account_data.is_valid():
                        if current_account_data.validated_data['is_default'] is True:
                            CurrentAccount.objects.filter(user_id=user_id).update(is_default=False)
                        current_data = current_account_data.save(user_id=user_id)
                        # BCurrentBalance.objects.create(current_id=current_data.id, user_id = user_id)
                        logging.info(f"Current account created successfully for user_id : {user_id}")
                        populate_current_file(
                            {'id': current_data.id, 'acc_no': current_data.acc_no, 'uuid': current_data.acc_uuid,
                              'default': current_data.is_default, 'activity': 'created',
                             'populate_on': datetime.datetime.now(), 'user_id': current_data.user_id})
                        # send_mail('Account Created', f"Account for {savings_data.acc_purpose} created successfully",
                        #           settings.EMAIL_HOST_USER, (request.session['email'],), fail_silently=False)
                        populate_user_log({"user_id": user_id, "action": "Current Account Created"})
                        return JsonResponse({'status': settings.SUCCESS, "message": 'Account Created Successfully','data': {"Acc_id": current_data.id, "acc_no": current_data.acc_no,'uuid': current_data.acc_uuid}})
                    return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_DATA,'message': current_account_data.errors})
                if request.method == 'PUT':
                    acc_uuid = current_account_data['acc_uuid']
                    is_default = current_account_data['is_default']
                    try:
                        CurrentAccount.objects.all().update(is_default=False)
                        CurrentAccount.objects.filter(acc_uuid=acc_uuid).update(is_default=is_default)
                        logging.info(f"Current account updated successfully for user_id : {user_id}")
                        acc_data = CurrentAccount.objects.get(acc_uuid=acc_uuid)
                        populate_current_file(
                            {'id': acc_data.id, 'acc_no': acc_data.acc_no, 'uuid': acc_data.acc_uuid,
                              'default': acc_data.is_default, 'activity': 'updated',
                             'populate_on': datetime.datetime.now(), 'user_id': acc_data.user_id})
                        populate_user_log({"user_id": user_id, "action": "Current Account Updated"})
                        return JsonResponse({'status': settings.SUCCESS, "message": "Data updated successfully",
                                             'data': {"uuid": acc_data.acc_uuid, "acc_no": acc_data.acc_no}})
                    except Exception as e:
                        logging.error({"exception": e})
                        return JsonResponse({'status': settings.FAILED, "message": f"No account is active with {e}"})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                     "message": f"Not a valid request {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, "message": f"No account is active with {e}"})


# LINKED ACCOUNT-------------------------------------------------------------------------------


@csrf_exempt
def linked_account(request):
    linked_data = JSONParser().parse(request)
    user_id = linked_data['user_id']
    user_token = linked_data['user_token']
    primary_acc = linked_data['primary_id']
    try:
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1] and user_authenticate[2]:
                if request.method == "POST":
                    linked_mob = linked_data['mob_no']
                    try:
                        user_detail = user_basic_info.objects.get(mob_no=linked_mob)
                        is_primary = user_detail.is_primary
                    except:
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,"message": f"No user exist with {linked_mob}"})
                    if is_primary:
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST, "message": f"Primary User"})
                    check_link_limit = check_limit({"user_id":user_id})
                    if check_link_limit[0]:
                        linked_data = LinkedAccountSerializer(data=linked_data)
                        if linked_data.is_valid():
                            linked_user = linked_data.save(created_by_id=user_id, created_for_id=user_detail.id,
                                                           primary_id=primary_acc)
                            logging.info(
                                f"Linked account created successfully by user_id : {user_id} for linked_user: {linked_user.created_for}")
                            populate_user_log({"user_id": user_id, "action": "Linked Account Created"})
                            return JsonResponse({"status": settings.SUCCESS, "message": f"Created Successfully"})
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                             "message": linked_data.errors})
                    return JsonResponse({"status":settings.FAILED, "error_code":check_link_limit[2],"message":check_link_limit[1]})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                     "message": f"Not a valid request {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, "message": f"No account is active with {e}"})


# GET LIST OF ACCOUNT USING THEIR TYPE (saving,current,linked)----------------------------------------------------------


@csrf_exempt
def get_accounts(request):
    try:
        account_data = JSONParser().parse(request)
        user_id = account_data['user_id']
        user_token = account_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                acc_type = account_data['acc_type']
                user_account_data = get_user_account(user_id, acc_type)
                return JsonResponse({'status': settings.SUCCESS, 'data': user_account_data})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST, "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


# GET PARTICULAR ACCOUNT USING it's UUID-------------------------------------------------------------

@csrf_exempt
def get_particular_account(request):
    try:
        saving_account_data = JSONParser().parse(request)
        user_id = saving_account_data['user_id']
        user_token = saving_account_data['user_token']
        acc_uuid = saving_account_data['acc_uuid']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "POST":
                acc_data_ = acc_data(acc_uuid)
                return JsonResponse({'status': settings.SUCCESS, 'data': acc_data_})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST, "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})

# CONFIGURE ACCOUNT USING IT's UUID------------------------------------------------

@csrf_exempt
def config_account(request):
    try:
        global config_data
        global config_account
        global acc_type
        config_data_update = JSONParser().parse(request)
        user_id = config_data_update['user_id']
        user_token = config_data_update['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if request.method == "PUT":
                config_uuid = config_data_update['acc_uuid']
                if config_uuid.startswith('BSAV'):
                    acc_id = SavingAccount.objects.get(acc_uuid = config_uuid).id
                    config_data = SavingAccountConfigure.objects.get(saving_id=acc_id)
                    config_account = ConfigSavingAccountSerializer(config_data, data=config_data_update)
                    acc_type = 'saving'
                elif config_uuid.startswith('BCUR'):
                    acc_id = CurrentAccount.objects.get(acc_uuid = config_uuid).id
                    config_data = CurrentAccountConfigure.objects.get(current_id=acc_id)
                    config_account = ConfigCurrentAccountSerializer(config_data, data=config_data_update)
                    acc_type = 'current'
                elif config_uuid.startswith('BLIN'):
                    acc_id = LinkedAccount.objects.get(acc_uuid=config_uuid).id
                    config_data = LinkedAccountConfigure.objects.get(linked_id=acc_id)
                    config_account = ConfigLinkedAccountSerializer(config_data, data=config_data_update)
                    acc_type = 'linked'
                else:
                    return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_DATA,
                                         "message": 'Given uuid type is invalid'})
                if config_data.is_expire:
                    return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ACCOUNT_EXPIRED,
                                         'message': "Account Expired "})
                if config_account.is_valid():
                    config_account.save()
                    logging.info(f"{acc_type} account configured successfully with uuid {config_uuid}")
                    populate_user_log({"user_id": user_id, "action": f"{acc_type} Account Configured"})
                    return JsonResponse({'status': settings.SUCCESS, "message": 'Account Configured Successfully',
                                         'data': {'acc_uuid': config_uuid}})
                return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_DATA,
                                     'message': config_account.errors})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST,
                                 "message": f"Method is not valid {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error(e)
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})

# CHANG WALLET TPIN IF FORGET PASSWORD----------------------------------------------

@csrf_exempt
def change_wallet_tpin(request):
    wallet_data = JSONParser().parse(request)
    user_id = wallet_data['user_id']
    acc_uuid = wallet_data['acc_uuid']
    tpin = wallet_data['tpin']
    try:
        if acc_uuid.startswith('BWAL'):
            BWallet.objects.filter(user_id = user_id, wallet_uuid = acc_uuid).update(tpin = make_password(tpin))
            return JsonResponse({'status':settings.SUCCESS, 'message':f"TPIN updated successfully"})
        return JsonResponse({"status":settings.FAILED, 'error_code':settings.ERROR_INVALID_DATA,"message": f"Given acc_uuid {acc_uuid} is invalid" })
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})

#CHECK WALLET TPIN ======-------------------------------------

@csrf_exempt
def wallet_tpin(request):
    try:
        user_wallet_data = JSONParser().parse(request)
        user_id  = user_wallet_data['user_id']
        tpin = user_wallet_data['tpin']
        try:
            wallet_data = BWallet.objects.get(user_id=user_id)
            inserted_tpin = wallet_data.tpin
            if check_password(tpin,inserted_tpin):
                return JsonResponse({"status":settings.SUCCESS,'message':'TPIN verified'})
            return JsonResponse({"status":settings.FAILED,'error_code':settings.ERROR_VALUE_NOT_MATCH,'message':'TPIN not match'})
        except Exception as e:
            logging.error({"exception": e})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


# CHANGE TPIN OF ANY ACCOUNT USIN IT"S uuid-------------------------------------------------------


@csrf_exempt
def change_tpin(request):
    try:
        acc_data = JSONParser().parse(request)
        user_id = acc_data['user_id']
        user_token = acc_data['user_token']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            tpin = acc_data['tpin']
            if request.method == "POST":
                acc_uuid = acc_data['acc_uuid']
                if acc_uuid.startswith("BSAV"):
                    SavingAccount.objects.filter(acc_uuid=acc_uuid).update(tpin=make_password(tpin))
                elif acc_uuid.startswith('BCUR') :
                    CurrentAccount.objects.filter(acc_uuid=acc_uuid).update(tpin=make_password(tpin))
                elif acc_uuid.startswith('BLIN'):
                    LinkedAccount.objects.filter(acc_uuid=acc_uuid).update(tpin=make_password(tpin))
                elif acc_uuid.startswith('BWAL'):
                    BWallet.objects.filter(wallet_uuid=acc_uuid).update(tpin=make_password(tpin))
                else:
                    return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_DATA,"message": 'Given uuid type is invalid'})
                return JsonResponse({'status': settings.SUCCESS, 'message':'TPIN Changed successfully'})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_INVALID_REQUEST, "message": f"Not a valid request {request.method}"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})


# CHECK IF TPIN IS SAME FOR TWO ACCOUNT OF SAME USER, SAME TYPE-------------------------------------------------


@csrf_exempt
def pin_validation(request):
    try:
        tpin_data = JSONParser().parse(request)
        user_id = tpin_data['user_id']
        user_token = tpin_data['user_token']
        tpin = tpin_data['tpin']
        acc_type = tpin_data['acc_type']
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if acc_type == "saving":
                acc_detail = SavingAccount.objects.filter(user_id=user_id)
                for user_current in acc_detail:
                    sav = SavingAccount.objects.get(id=user_current.id)
                    if check_password(tpin, sav.tpin):
                        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_EXIST, 'message': 'TPIN already exist'})
            elif acc_type == "current":
                acc_detail = CurrentAccount.objects.filter(user_id=user_id)
                for user_current in acc_detail:
                    cur = CurrentAccount.objects.get(id=user_current.id)
                    if check_password(tpin, cur.tpin):
                        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_EXIST, 'message': 'TPIN already exist'})
            elif acc_type == "linked":
                acc_detail = LinkedAccount.objects.filter(user_id=user_id)
                for user_current in acc_detail:
                    sav = LinkedAccount.objects.get(id=user_current.id)
                    if check_password(tpin, sav.tpin):
                        return JsonResponse({'status': settings.SUCCESS, 'error_code': settings.ERROR_EXIST, 'message': 'TPIN already exist'})
            return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_NOT_EXIST, 'message': "TPIN not exist"})
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({'status': settings.FAILED, 'error_code': settings.ERROR_ERROR_UNKNOWN, 'message': f'Unknown error \n {e}'})