import csv
import logging
from django.contrib.sites.shortcuts import get_current_site
from django.http import JsonResponse, HttpResponse
from django.utils.baseconv import base64
from future.moves import urllib
from .serializers import *
from rest_framework.parsers import JSONParser
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
import json
from django.contrib.auth.hashers import make_password, check_password
from django.db import transaction
from .forms import *
from django.shortcuts import get_object_or_404
from django.db.models import F
from django.db.models import Q
from blytics_transaction.models import *from udf.create_file import *
from datetime import datetime
import requests
from udf.udf import *
from blytics_account.models import *
from blytics_transaction.udf_txn import check_recepient_acc, pagination
from general_purpose.notification import *
from general_purpose.notification import send_notification
from django.conf import settings
from blytics_account.models import LinkedAccountLimit


@csrf_exempt
def signup_user(request):
    try:
        user_register = JSONParser().parse(request)
        with transaction.atomic():
            if request.method == "POST":
                try:
                    user_phone_detail_ =user_register["user_phone"]
                    if user_phone_detail_ == None or user_phone_detail_=="null":
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": "Phone details not given "})
                except Exception as e:
                    print("user phone detail")
                try:
                    email = user_register["email"]
                    if email == "" or email == "null" or email==None:
                        user_register.pop("email")
                    else:
                        user_register["email"] = user_register["email"].lower()
                except Exception as e:
                    print("No email sent")
                user_register = user_basic_serializer(data=user_register)
                if user_register.is_valid():
                    user = user_register.save()
                    user_token = session_create(user.id, "signup")
                    mobile_data = user_phone_detail.objects.get(user_id=user.id)
                    data = json.dumps({"firstname": user.first_name, "mobile_no": user.mob_no,"email": user.email})
                    try:
                        send_mail("Sign up Successfully", f"You\"ve signed-up successfully", settings.EMAIL_HOST_USER, (user.email,), fail_silently=False)
                    except Exception as e:
                        print("Email Not Registered")
                    logging.info(f"User created with {data}")
                    login_logout_info.objects.create(login_time=datetime.now(), user_id=user.id)
                    create_b_wallet(user.id)
                    wallet_uuid = BWallet.objects.get(user_id=user.id).wallet_uuid
                    populate_user_file({"id":user.id,"first_name":user.first_name,
                                    "last_name":user.last_name,"dob":user.dob,"gender":user.gender,"mob_no":user.mob_no,"email":user.email,"address":user.address,
                                    "state":user.state,"country":user.country,"pin_code":user.pin_code,"local":user.is_local
                                    , "primary": user.is_primary, "activity":"Sign up"})
                    populate_mobile_file({'id':mobile_data.id, 'mob_no':mobile_data.mob_no, 'country_code':mobile_data.country_code, 'version':mobile_data.device_data["version"], 'device_id':mobile_data.device_data["device_id"],
                                        'device_model':mobile_data.device_data["device_model"],  'activity':"added",'date':mobile_data.populate_on, 'user_id':mobile_data.user_id})
                    populate_user_log({"user_id": user.id, "action": "Registered"})
                    send_notification({"title":"Signup", "message":f"{user.first_name} {user.last_name} Signup Successfully", "token":user_phone_detail_["device_token"], "user_id":user.id})
                    return JsonResponse({"status": settings.SUCCESS, "message": "User signup Successfully", "data": {"user_id": user.id, "user_token": user_token, "wallet_uuid":wallet_uuid,"is_primary":user.is_primary,"is_local":user.is_local}})
                logging.error(user_register.errors)
                message = custom_error(user_register.errors)
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": message[0]})
            if request.method == "PUT":
                user_id = user_register["user_id"]
                user_token = user_register["user_token"]
                try:
                    user_data = user_basic_info.objects.get(id=user_id)
                except Exception as e:
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,
                                         "message": "Data not found"})
                user_update = user_detail_update(user_data, data=user_register)

                user_authenticate = authenticate_user(user_id, user_token)
                if user_authenticate[0]:
                    if user_authenticate[1]:
                        if user_update.is_valid():
                            user_info = user_update.save()
                            if user_register.get("first_name") or user_register.get("last_name"):
                                url = f"http://{get_current_site(request)}/transaction/qrcode"
                                url_data = {"user_id": user_id, "user_token": user_token, "update_qr": True}
                                requests.post(url=url, data=json.dumps(url_data))
                            user_access_detail.objects.filter(user_id=user_id).update(updated_at=datetime.now())
                            send_mail("Profile Updated ",
                                      f" {user_info.first_name} {user_info.last_name} Your information  updated successfully at {datetime.now()}",settings.EMAIL_HOST_USER,
                                      (user_info.email,), fail_silently=False)
                            logging.info(f"User with {user_info.email} updated info at {datetime.now()}")
                            populate_user_file({"id": user_info.id, "first_name": user_info.first_name,
                                              "last_name": user_info.last_name, "dob": user_info.dob, "gender": user_info.gender,
                                              "mob_no": user_info.mob_no, "email": user_info.email, "address": user_info.address,
                                              "state": user_info.state, "country": user_info.country, "pin_code": user_info.pin_code,
                                              "local": user_info.is_local
                                                 , "primary": user_info.is_primary, "activity": "Data Updated"})
                            populate_user_log({"user_id": user_id, "action": "Updated Info"})
                            return JsonResponse({"status": settings.SUCCESS, "message": "User updated successfully"})
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": {"error": user_update.errors}})
                    return JsonResponse(settings.NOT_AUTHORIZED)
                return JsonResponse(settings.NOT_AUTHENTICATED)
            return JsonResponse(
                {"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": "Invalid Request"})
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown Error \n {e}"})


@csrf_exempt
def linked_user(request):
    try:
        with transaction.atomic():
            linked_user = JSONParser().parse(request)
            user_id = linked_user["user_id"]
            user_token = linked_user["user_token"]
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                if user_authenticate[1] and user_authenticate[2]:
                    buser = linked_user.get("buser")
                    linked_user_id = linked_user.get("linked_user_id")
                    if request.method == "POST":
                        chargeable = linked_user.get("chargeable") if linked_user.get("chargeable") is not None else False
                        link_charge = linked_user.get("link_charge") if linked_user.get("link_charge") is not None else False
                        amount = 12500
                        uuid = linked_user.get("uuid")
                        response = {"status":"default"}
                        if link_charge:
                            url = f"http://{get_current_site(request)}/transaction/link-account-service"
                            data_send = {"user_id": user_id, "user_token": user_token, "chargeable":chargeable, "link_charge": link_charge, "amount": amount, "uuid": uuid}
                            send_request = requests.post(url=url, data=json.dumps(data_send))
                            response = send_request.json()
                        if response.get('status') == settings.SUCCESS or response.get('status') == "default":
                            delivery_address = linked_user.get("address")
                            relation = linked_user.get("relation")
                            try:
                                linked_user_limit = LinkedAccountLimit.objects.get(primary_user_id=user_id)
                                primary_link = RelatedLinkedPrimary.objects.filter(primary_id=user_id)
                                if len(primary_link) >= int(linked_user_limit.max_limit):
                                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_LIMIT_EXCEED,
                                                         "message": "You will be charge 12500 NGN to create linked user. "})
                            except:
                                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,
                                                     "message": "You will be charge 12500 NGN to create linked user."})
                            if relation == None or relation == "":
                                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                                 "message": "Mention Relation"})
                            if buser is True:
                                try:
                                    linked_user = user_basic_info.objects.get(id=linked_user_id)
                                    RelatedLinkedPrimary.objects.create(primary_id=user_id, secondary_id=linked_user_id,
                                                                        relation=relation, delivery_address=delivery_address,
                                                                        buser=buser)
                                    LinkedAccountLimit.objects.get(primary_user_id=user_id).update(limit_reached=F('limit_reached')+1)

                                    data = json.dumps({"firstname": linked_user.first_name, "mobile_no": linked_user.mob_no,
                                                       "email": linked_user.email})
                                    logging.info(f"Linked User created with {data}")
                                    populate_user_file({"id": linked_user.id, "first_name": linked_user.first_name,
                                                        "last_name": linked_user.last_name, "dob": linked_user.dob,
                                                        "gender": linked_user.gender, "mob_no": linked_user.mob_no,
                                                        "email": linked_user.email, "address": linked_user.address,
                                                        "state": linked_user.state, "country": linked_user.country,
                                                        "pin_code": linked_user.pin_code, "local": linked_user.is_local,
                                                        "primary": linked_user.is_primary,
                                                        "activity": f"Linked user Created by {user_id}"})
                                    populate_user_log({"user_id": user_id, "action": "Register Linked User"})
                                    populate_user_log({"user_id": linked_user.id, "action": "Registered as linked user"})
                                    return JsonResponse({"status": settings.SUCCESS, "message": "BUser  Registered as Linked User Successfully"})
                                except:
                                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                                         "message": "Invalid Linked User Data"})
                            else:
                                if linked_user["user_phone"].get("mob_no") == "" or linked_user["user_phone"].get("mob_no")==None:
                                    linked_user.pop("user_phone")
                                linked_user = LinkedUserSerializer(data=linked_user)
                                if linked_user.is_valid():
                                    linked_user = linked_user.save()
                                    linked_user_id = linked_user.id
                                    linked = RelatedLinkedPrimary.objects.create(primary_id=user_id, secondary_id=linked_user_id, relation=relation, delivery_address=delivery_address, buser=buser)
                                    data = json.dumps({"firstname": linked_user.first_name, "mobile_no": linked_user.mob_no,
                                                       "email": linked_user.email})
                                    logging.info(f"Linked User created with {data}")
                                    populate_user_file({"id": linked_user.id, "first_name": linked_user.first_name, "last_name": linked_user.last_name, "dob": linked_user.dob, "gender": linked_user.gender, "mob_no": linked_user.mob_no,
                                                        "email": linked_user.email, "address": linked_user.address, "state": linked_user.state, "country": linked_user.country, "pin_code": linked_user.pin_code,"local": linked_user.is_local,
                                                        "primary": linked_user.is_primary, "activity": f"Linked user Created by {user_id}"})
                                    populate_user_log({"user_id": user_id, "action": "Register Linked User"})
                                    populate_user_log({"user_id": linked_user.id, "action": "Registered as linked user"})
                                    return JsonResponse({"status": settings.SUCCESS, "message": "Linked User Registered Successfully"})
                                else:
                                    logging.error(linked_user.errors)
                                    message = custom_error(linked_user.errors)
                                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": message[0]})
                        return JsonResponse(response)

                    if request.method == "PUT":
                        try:
                            user_data = user_basic_info.objects.get(id=linked_user_id)
                        except Exception as e:
                            return JsonResponse({"status": settings.FAILED, "message": f"No user exist ", "error_code": settings.ERROR_NOT_EXIST})
                        linked_user_update = LinkedUserUpdateSerializer(user_data, data=linked_user)
                        if linked_user_update.is_valid():
                            linked_user_updated = linked_user_update.save()
                            user_access_detail.objects.filter(user_id=user_id).update(updated_at=datetime.now())
                            send_mail("Profile Updated ", f"{linked_user_updated.first_name} {linked_user_updated.last_name} information  updated successfully at {datetime.now()}",
                                      settings.EMAIL_HOST_USER, (linked_user_updated.email,), fail_silently=False)
                            logging.info(f"User with {linked_user_updated.first_name} updated info at {datetime.now()}")
                            populate_user_file({"id": linked_user_updated.id, "first_name": linked_user_updated.first_name,
                                                "last_name": linked_user_updated.last_name, "dob": linked_user_updated.dob,
                                                "gender": linked_user_updated.gender,
                                                "mob_no": linked_user_updated.mob_no, "email": linked_user_updated.email,
                                                "address": linked_user_updated.address,
                                                "state": linked_user_updated.state, "country": linked_user_updated.country,
                                                "pin_code": linked_user_updated.pin_code,
                                                "local": linked_user_updated.is_local
                                                   , "primary": linked_user_updated.is_primary,
                                                "activity": f"Linked user Created by {user_id}"})
                            populate_user_log({"user_id": linked_user_updated.id, "action": "Linked User info updated"})
                            populate_user_log({"user_id": user_id, "action": "Update Linked use info"})

                            return JsonResponse({"status": settings.SUCCESS, "message": "Linked User updated successfully"})
                        return JsonResponse(
                            {"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                             "message": {"error": linked_user_update.errors}})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                         "message": "Invalid Request"})
                return JsonResponse(settings.NOT_AUTHORIZED)
            return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "message": f"unknown error\n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def update_mob_no(request):
    mob_data = JSONParser().parse(request)
    user_id = mob_data["user_id"]
    user_token = mob_data["user_token"]
    try:
        with transaction.atomic():
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                if user_authenticate[1]:
                    if request.method == "PUT":
                        try:
                            user_mob_detail = user_phone_detail.objects.get(user_id=user_id)
                        except Exception as e:
                            return JsonResponse({"not_exist": f"No user exist "})
                        mob_data = user_phone_serializer(user_mob_detail, data=mob_data)
                        if mob_data.is_valid():
                            mobile_data = mob_data.save()
                            user_info = user_basic_info.objects.get(id=user_id)
                            url = f"http://{get_current_site(request)}/transaction/qrcode"
                            url_data = {"user_id": user_id, "user_token": user_token, "update_qr": True}
                            requests.post(url=url, data=json.dumps(url_data))
                            send_mail("Mobile No. Updated ", f" mobile no  updated successfully at {datetime.now()}",
                                      settings.EMAIL_HOST_USER, (user_info.email,), fail_silently=False)
                            logging.info(f"Mobile no {mob_data.validated_data['mob_no']} successfully updated at {datetime.now()}")
                            populate_mobile_file({'id': mobile_data.id, 'mob_no': mobile_data.mob_no,
                                                'country_code': mobile_data.country_code,
                                                'version': mobile_data.device_data["version"],
                                                'device_id': mobile_data.device_data["device_id"],
                                                'device_model': mobile_data.device_data["device_model"],
                                                'activity': "updated", 'date': mobile_data.populate_on, 'user_id':mobile_data.user_id})
                            populate_user_log({"user_id": user_id, "action": "Update Mobile no"})
                            return JsonResponse({"status": settings.SUCCESS, "message": "Mob no. updated successfully"})
                        message = custom_error(mob_data.errors)
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                             "message": message[0]})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                         "message": f"Requested Method {request.method} is invalid"})
                return JsonResponse(settings.NOT_AUTHORIZED)
            return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def register_bvn(request):
    user_id = request.POST.get("user_id")
    user_token = request.POST.get("user_token")
    try:
        with transaction.atomic():
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                if  user_authenticate[1]:
                    if request.method == "POST":
                        try:
                            verified = user_verification.objects.filter(user_id=user_id)
                            if verified.exists():
                                bvn_verified = verified.bvn_verified
                                doc_verified = verified.doc_verified
                                if bvn_verified == True and doc_verified == True:
                                    return JsonResponse({"status":settings.FAILED, "error_code": settings.ERROR_EXIST,"message": "Verified BVN for this user already exist"})
                                return JsonResponse({"status":settings.FAILED, "error_code": settings.ERROR_EXIST,"message": "BVN for this user already exist"})
                        except Exception as e:
                            bvn_info = user_verification.objects.filter(user_id=user_id)
                            if bvn_info.exists():
                                return JsonResponse({"status":settings.FAILED, "error_code": settings.ERROR_EXIST,"message": "BVN for this user already exist"})
                        bvn_data = user_bvn_form(request.POST or None, request.FILES)
                        if bvn_data.is_valid():
                            bvn_data_partial = bvn_data.save(commit=False)
                            bvn_data_partial.user_id = user_id
                            # bvn_data_partial.save()
                            url = f"http://{get_current_site(request)}/user/"
                            bvn_auth = bvn_authenticate(bvn_data.data["bvn_number"], url)
                            doc_auth = check_doc({"identity_proof": bvn_data_partial.identity_proof, "address_proof":bvn_data_partial.address_proof,
                                                   "identity_doc": str(bvn_data_partial.identity_proof_document),
                                                   "address_": str(bvn_data_partial.address_proof_document)}, url)
                            bvn_data_partial.bvn_verified = bvn_auth
                            bvn_data_partial.doc_verified = doc_auth
                            bvn_data_partial.save()
                            populate_bvn_file({'id': bvn_data_partial.user_id, 'bvn': bvn_data_partial.bvn_number, 'identity_proof': bvn_data_partial.identity_proof, 'identity_path': bvn_data_partial.identity_proof_document, 'address_proof': bvn_data_partial.address_proof,
                                 'address_path': bvn_data_partial.address_proof_document, 'activity': 'created', 'date': bvn_data_partial.populate_on, 'user_id': bvn_data_partial.bvn_number})
                            user_permission = user_permit(doc_auth)
                            email = user_basic_info.objects.get(id=user_id).email
                            send_mail("BVN Registered Successfully",
                                      f"BVN registered successfully. May take time to verify documents",
                                      settings.EMAIL_HOST_USER, (email,), fail_silently=False)
                            populate_user_log({"user_id": user_id, "action": "BVN added"})
                            return JsonResponse(
                                {"status": settings.SUCCESS, "message": "Bvn Registered Successfully",
                                 "data": {"user_permission": user_permission, "data_saved": True}})
                        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                             "message": bvn_data.errors})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                         "message": f"Requested method {request.method} is invalid"})
                return JsonResponse(settings.NOT_AUTHORIZED)
            return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def update_bvn(request):
    try:
        global doc_type1
        global doc_type2
        with transaction.atomic():
            if request.method == "POST":
                bvn_update = ""
                user_id = request.POST.get("user_id")
                user_token = request.POST.get("user_token")
                user_authenticate = authenticate_user(user_id, user_token)
                if user_authenticate[0]:
                    if user_authenticate[1]:
                        try:
                            bvn_data = user_verification.objects.get(user_id=user_id)
                            bvn_verified = bvn_data.bvn_verified
                            doc_verified = bvn_data.doc_verified
                            if bvn_verified == True and doc_verified == True:
                                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_EXIST,
                                                     "message": "Verified BVN for this user already exist"})
                        except Exception as e:
                            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST})
                        bvn_update = user_bvn_form(request.POST or None, request.FILES, instance=bvn_data)
                        if bvn_update.is_valid():
                            bvn_update_partial = bvn_update.save(commit=False)
                            url = f"http://{get_current_site(request)}/user/"
                            bvn_auth = bvn_authenticate(bvn_update_partial.bvn_number, url)
                            doc_auth = check_doc({"identity_proof": bvn_update_partial.identity_proof,
                                                  "address_proof": bvn_update_partial.address_proof,
                                                  "identity_doc": str(bvn_update_partial.identity_proof_document),
                                                  "address_": str(bvn_update_partial.address_proof_document)}, url)
                            bvn_update_partial.bvn_verified = bvn_auth
                            user_permission = user_permit(doc_auth)
                            bvn_update_partial.doc_verified = doc_auth
                            bvn_update_partial.save()
                            email = user_basic_info.objects.get(id = user_id).email
                            send_mail("BVN Updated ",
                                      f"Your BVN is Updated Successfully. May take time to authenticate all your documents.",
                                      settings.EMAIL_HOST_USER, (email,), fail_silently=False)
                            user_access_detail.objects.filter(user_id=user_id).update(updated_at=datetime.now())
                            populate_bvn_file(
                                {'id': bvn_update_partial.user_id, 'bvn': bvn_update_partial.bvn_number,
                                 'identity_proof': bvn_update_partial.identity_proof,
                                 'identity_path': bvn_update_partial.identity_proof_document,
                                 'address_proof': bvn_update_partial.address_proof,
                                 'address_path': bvn_update_partial.address_proof_document, 'activity': 'created',
                                 'date': bvn_update_partial.populate_on, 'user_id': bvn_update_partial.bvn_number})
                            populate_user_log({"user_id": user_id, "action": "BVN Updated"})

                            return JsonResponse(
                                {"status": settings.SUCCESS, "message": "BVN updated successfully",
                                 "data": {"user_permission": user_permission,"data_saved":True}})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA,
                                         "message": bvn_update.errors})
                return JsonResponse(settings.NOT_AUTHORIZED)
            return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def get_user_profile(request):
    try:
        user_data = JSONParser().parse(request)
        user_id = user_data["user_id"]
        user_token = user_data["user_token"]
        if request.method == "POST":
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                get_data = get_profile(user_id)
                try:
                    user_avatar_ = user_avatar.objects.get(user_id=user_id)
                    avatar_id = user_avatar_.avatar_id
                    try:
                        avatar_default =DefaultAvatar.objects.get(id=avatar_id).avatar
                        avatar_default = f"http://{get_current_site(request).domain}/media/{avatar_default}"
                    except Exception as e:
                        avatar_default = "No default image set by User"
                    get_data["avatar"] = {"default_avatar": avatar_default, "avatar_image": f"http://{get_current_site(request).domain}/media/{user_avatar_.avatar_image}","updated": user_avatar_.updated}
                except Exception as e:
                    get_data["avatar"] = {"default_avatar": "", "avatar_image": "", "updated": "NO"}
                return JsonResponse({"status":  settings.SUCCESS,"data": get_data})
            return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Requested method {request.method} is invalid"})
    except Exception as e:
        logging.warning(e)
        return JsonResponse({"status": settings.FAILED, "message": f"Unknown error \n {e}", "error_code": settings.ERROR_ERROR_UNKNOWN})


@csrf_exempt
def user_login(request):
    try:
        # with transaction.atomic():
        if request.method == "POST":
            data = JSONParser().parse(request)
            device_data_ = data["device_data"]
            device_token = data["device_token"]
            username = data["user"]
            password = data["password"]
            log_in_via = ""
            try:
                user_data = user_basic_info.objects.filter(mob_no=username)
                log_in_via = "mobile_no"
            except Exception as e:
                user_data = user_basic_info.objects.filter(email=username)
                log_in_via = "email"
            if user_data.exists():
                user_data = user_data[0]
                device = user_phone_detail.objects.get(user_id=user_data.id)
                # if str(device_data_) == str(device_data) and device_token == token:

                if check_password(password, user_data.password):
                    session_token = session_create(user_data.id, "login")
                    user_id = user_data.id
                    login_logout_info.objects.create(login_time=datetime.now(), logout_time=datetime.now(),
                                                     user_id=user_id)
                    user_data = user_basic_info.objects.get(id=user_id)
                    user_phone_detail.objects.filter(user_id=user_id, mob_no=user_data.mob_no).update(device_token=device_token)
                    user_name = f"{user_data.first_name} {user_data.last_name}"
                    data = json.dumps({"username": user_name, "mob_no": user_data.mob_no,"login_using":log_in_via})
                    logging.info(f"{data} logged-in ")
                    wallet_uuid = BWallet.objects.get(user_id=user_id).wallet_uuid
                    populate_user_log({"user_id": user_id, "action": "User Logged-in"})
                    return JsonResponse({"status": settings.SUCCESS, "message": "login successfully",
                                         "data": {"user_id": user_data.id, "user_token": session_token, "wallet_uuid":wallet_uuid,"country_code":device.country_code,"mobile_no":user_data.mob_no,"is_primary":user_data.is_primary,"is_local":user_data.is_local}})
                try:
                    UserBlock.objects.create(login_try=1, user_id=user_data.id)
                except Exception as e:
                    UserBlock.objects.filter(user_id=user_data.id).update(login_try=F("login_try") + 1)
                    try_login = UserBlock.objects.get(user_id=user_data.id)
                    if try_login.login_try == 3:
                        UserBlock.objects.filter(user_id=user_data.id).update(block_time=datetime.now(),
                                                                              is_block=True)
                        return JsonResponse({"status": settings.FAILED, "message": "Max limit exceed",
                                             "error_code": settings.ERROR_USER_BLOCKED})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_VALUE_NOT_MATCH,
                                         "message": "Given password is not  correct"})
                # return JsonResponse({"status": settings.FAILED, "error_code":settings.ERROR_VALUE_NOT_MATCH,"message":"User has changed the device"})
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,
                                 "message": f"no user  exist with {username}"})
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                             "message": f"Not a valid request {request.method}"})
    except Exception as e:
        logging.error({"exception": e})
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def user_logout(request):
    try:
        if request.method == "DELETE":
            user = JSONParser().parse(request)
            user_id = user["user_id"]
            user_token = user["user_token"]
            user_info = user_basic_info.objects.get(id=user_id)
            if user_info.in_session:
                user_authenticate = authenticate_user(user_id, user_token)
                if user_authenticate[0]:
                    session_destroy(user_id)
                    user_access_detail.objects.filter(user_id=user_id).update(last_logout=datetime.now())
                    try:
                        last_login_info = login_logout_info.objects.filter(user_id=user_id).order_by("-id")[0].id
                    except Exception as e:
                        last_login_info = login_logout_info.objects.get(user_id=user_id)
                    login_logout_info.objects.filter(id=last_login_info).update(logout_time=datetime.now())
                    data = json.dumps({"username": f"{user_info.first_name} {user_info.last_name}", "mob_no": user_info.mob_no})
                    logging.info(f"{data} logged-out successfully")
                    return JsonResponse({"status": settings.SUCCESS, "message": "logged-out successfully"})
                return JsonResponse(settings.NOT_AUTHENTICATED)
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                 "message": "User not logged-in"})
        return JsonResponse(
            {"error_code": settings.ERROR_INVALID_REQUEST, "message": f"Invalid method {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def check_exist(request):
    try:
        with transaction.atomic():
            if request.method == "POST":
                data = JSONParser().parse(request)
                username = data["user"]
                check_for = data["check_for"]
                global user_data
                try:
                    user_mobile = user_phone_detail.objects.filter(Q(mob_no=username) | Q(con_mob=username))
                    if user_mobile.exists():
                        user_data = user_basic_info.objects.filter(id=user_mobile[0].user_id)
                    cred = "Mobile No."
                except Exception as e:
                    user_data = user_basic_info.objects.filter(email=username)
                    if user_data.exists():
                        user_mobile = user_phone_detail.objects.filter(mob_no=user_data[0].mob_no)
                    cred = "Email"
                if user_data.exists() and user_mobile.exists():
                    if int(check_for)==0:
                        return JsonResponse({"status":settings.SUCCESS, "error_code": settings.ERROR_EXIST, "message":f"User exist with given {cred}"})
                    else:
                        user_mobile = user_mobile[0]
                        user_data = user_data[0]
                        wallet_uuid = ""
                        wallet_tpin = ""
                        try:
                            user_avatar_ = user_avatar.objects.get(user_id=user_data.id)
                            if user_avatar_.updated == "avatar_image":
                                avatar_url = f"http://{get_current_site(request)}/media/{user_avatar_.avatar_image}"
                            elif user_avatar_.updated == "avatar_default":
                                default_avatar_id = user_avatar_.avatar_id
                                avatar_image = DefaultAvatar.objects.get(id =default_avatar_id).avatar
                                avatar_url = f"http://{get_current_site(request)}/media/{avatar_image}"
                        except:
                            avatar_url = ""
                        user_name = f"{user_data.first_name} {user_data.last_name}"
                        try:
                            wallet_data = BWallet.objects.get(user_id=user_data.id)
                            wallet_uuid = wallet_data.wallet_uuid
                            wallet_tpin = wallet_data.tpin
                            if wallet_tpin == None or wallet_tpin == "none" or wallet_tpin == "" or wallet_tpin == "null":
                                wallet_tpin = 0
                            else:
                                wallet_tpin = 1
                        except Exception as e:
                            wallet_data = ""
                        try:
                            sq = UserSecurityQuestion.objects.filter(user_id=user_data.id)
                            if sq.exists():
                                sq = 1
                            else:
                                sq = 0
                        except Exception as e:
                            sq = 0
                        if int(check_for) == 1:
                            data ={"user_id": user_data.id, "user_name": user_name, "email": "" if user_data.email == "null" or user_data.email == "" or user_data.email == None else user_data.email,
                                          "country_code":user_mobile.country_code, "mob_no": user_data.mob_no, "avatar_url": avatar_url,
                                          "primary": user_data.is_primary,"is_local":user_data.is_local, "wallet_uuid":wallet_uuid ,"tpin":wallet_tpin,"security_question":sq}
                        elif int(check_for) == 2:
                            data = {
                                "user_id": user_data.id, "first_name": user_data.first_name, "last_name":user_data.last_name, "email":"" if user_data.email == "null" or user_data.email == "" or user_data.email == None else user_data.email,
                                    "address": user_data.address, "state": user_data.state, "country": user_data.country, "pin_code": user_data.pin_code,"country_code":user_mobile.country_code, "mob_no": user_data.mob_no, "avatar_url": avatar_url,
                                    }
                        return JsonResponse({"status": settings.SUCCESS, "error_code": settings.ERROR_EXIST,
                                 "data": data})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,
                                     "message": f"{username} not exist"})
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def generate_otp(request):
    try:
        if request.method == "POST":
            email = JSONParser().parse(request)
            email = email["email"]
            otp = generateOTP()
            send_mail("OTP", f"Your OTP is {otp}", settings.EMAIL_HOST_USER, (email,), fail_silently=False)
            return JsonResponse({"status": settings.SUCCESS, "message": f"{otp}"})
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,"message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def password_update(request):
    try:
        with transaction.atomic():
            if request.method == "POST":
                data = JSONParser().parse(request)
                user = data["user"]
                password = data["password"]
                try:
                    user_basic_info.objects.filter(mob_no=user).update(password=make_password(password))
                    user_info = user_basic_info.objects.filter(mob_no=user)[0]
                    user_email = user_info.email
                    logging.info(f"Password change for user with mobile no. {user}")
                except Exception as e:
                    user_basic_info.objects.filter(email=user).update(password=make_password(password))
                    user_info = user_basic_info.objects.filter(mob_no=user)[0]
                    user_email = user_info.email
                logging.info(f"Password change for user with email {user}")
                PasswordData.objects.create(password=user_info.password,user_id=user_info.id)
                send_mail("Password change", f"Your Password Change successfully.", settings.EMAIL_HOST_USER, (user_email,),fail_silently=False)
                populate_user_log({"user_id": user_info.id, "action": "Password changed"})
                return JsonResponse({"status": settings.SUCCESS, "message": "Password updated successfully"})
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def get_user_avatar(request):
    try:
        if request.method == "GET":
            global image
            data = JSONParser().parse(request)
            user_id =data["user_id"]
            user_token = data["user_token"]
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                try:
                    user_avatar_data = user_avatar.objects.get(user_id=user_id)
                    if user_avatar_data.avatar_image.name != None :
                        image = {"image":f"http://{get_current_site(request).domain}/media/{user_avatar_data.avatar_image}"}
                    else:
                        avatar_id = user_avatar_data.avatar_id
                        avatar_image = DefaultAvatar.objects.get(id=avatar_id).avatar
                        image = {"image":f"http://{get_current_site(request).domain}/media/{avatar_image}"}
                except Exception as e:
                    image = "Not Found"
                return JsonResponse({"status":settings.SUCCESS , "data":{"image": image}})
            return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                         "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def avatar_view(request):
    try:
        avatar_default = ""
        if request.method == "POST":
            user_id = request.POST.get("user_id")
            user_token = request.POST.get("user_token")
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                try:
                    user_avatar_update = get_object_or_404(user_avatar, user_id=user_id)
                    avatar_data = user_avatar_form(request.POST or None, request.FILES, instance=user_avatar_update)
                except Exception as e:
                    avatar_data = user_avatar_form(request.POST or None, request.FILES)
                if avatar_data.is_valid():
                    avatar_partial = avatar_data.save(commit=False)
                    if request.POST.get("avatar_id") != None:
                        avatar_partial.updated = "avatar_default"
                    else:
                        avatar_partial.updated = "avatar_image"
                    user_id = avatar_data.data["user_id"]
                    avatar_partial.user_id = user_id
                    avatar_partial.save()
                    # send_mail("Profile Created ", f"DP added successfully.", settings.EMAIL_HOST_USER,
                    #           (request.session["email"],), fail_silently=False)
                    if avatar_partial.avatar_id != 0:
                        avatar_default = DefaultAvatar.objects.get(id=avatar_partial.avatar_id)
                        avatar_default = f"http://{get_current_site(request).domain}/media/{avatar_default.avatar}"
                    image_url = f"http://{get_current_site(request).domain}/media/{avatar_partial.avatar_image}"
                    return JsonResponse({"status": settings.SUCCESS, "message": "Profile added successfully", "data": {"user_id": user_id, "image_url": image_url, "avatar_default": avatar_default,"updated":avatar_partial.updated}})
                return JsonResponse(
                    {"status": settings.FAILED, "data": {"user_id": user_id, "error": avatar_data.errors}})
            return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                         "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def update_avatar(request):
    try:
        if request.method == "POST":
            avatar_default = ""
            user_id = request.POST.get("user_id")
            user_token = request.POST.get("user_token")
            user_authenticate = authenticate_user(user_id, user_token)
            if user_authenticate[0]:
                user_avatar_update = get_object_or_404(user_avatar, user_id=user_id)
                avatar_data = user_avatar_form(request.POST or None, request.FILES, instance=user_avatar_update)
                if avatar_data.is_valid():
                    avatar_partial = avatar_data.save(commit=False)
                    avatar_partial.user_id = user_id
                    if request.POST.get("avatar_id") != None:
                        avatar_partial.updated = "avatar_default"
                    else:
                        avatar_partial.updated = "avatar_image"
                    avatar_partial.save()
                    if avatar_partial.avatar_id != 0:
                        avatar_default = DefaultAvatar.objects.get(id=avatar_partial.avatar_id)
                        avatar_default = f"http://{get_current_site(request).domain}/media/{avatar_default.avatar}"
                    image_url = f"http://{get_current_site(request).domain}/media/{avatar_partial.avatar_image}"
                    url = f"http://{get_current_site(request)}/transaction/qrcode"
                    url_data = {"user_id":user_id,"user_token":user_token, "update_qr":True}
                    requests.post(url=url, data=json.dumps(url_data))
                    # send_mail("Profile Updated ", f"DP changed successfully.", settings.EMAIL_HOST_USER,
                    #           (request.session["email"],), fail_silently=False)
                    return JsonResponse({"status": settings.SUCCESS, "message": "Avatar updated successfully",
                                         "data": {"image_url": f"http://{get_current_site(request).domain}/media/{image_url}", "avatar_default": avatar_default,"updated":avatar_partial.updated}})
                return JsonResponse({"status": settings.FAILED, "data": {"error": avatar_data.errors}})
            return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,"message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def update_device(request):
    if request.method == "POST":
        device = JSONParser().parse(request)
        user_id = device["user_id"]
        mob_verified = device["mob_verified"]
        device_token = device["device_token"]
        device_data = device["device_data"]
        mob_no = device["mob_no"]
        user_contact_detail = user_phone_detail.objects.filter(mob_no=mob_no,user_id=user_id)
        if user_contact_detail.exists():
            mobile_data = user_phone_detail.objects.filter(mob_no=mob_no,user_id=user_id).update(device_token=device_token, mob_verified=mob_verified, device_data=device_data)
            mobile_data = mobile_data[0]
            DeviceData.objects.create(version=device_data["version"], api_level=device_data["api_level"], device_id=device_data["device_id"], fingerprint=device_data["fingerprint"],
                                      device_model=device_data["device_model"], user_id=user_id)
            populate_mobile_file(
                {'id': mobile_data.id, 'mob. no.': mobile_data.mob_no, 'country code': mobile_data.country_code,
                 'version': mobile_data.device_data["version"], 'device id': mobile_data.device_data["device_id"],
                 'device model': mobile_data.device_data["device_model"], 'activity': "added",
                 'date': mobile_data.populate_on, 'user_id': mobile_data.user_id})
            populate_user_log({"user_id": user_id, "action": "Device changed"})
            return JsonResponse({"status": settings.SUCCESS, "message": "Device data updated successfully"})
        return JsonResponse({"status": settings.FAILED,"error_code":settings.ERROR_NOT_EXIST,"message":f"No User exist with {mob_no}"})
    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,"message": f"Method is not valid {request.method}"})


@csrf_exempt
def login_with_otp(request):
    try:
        if request.method == "POST":
            data = JSONParser().parse(request)
            mob_no = data["mob_no"]
            user_data = ""
            try:
                user_data = user_basic_info.objects.get(mob_no=mob_no)
                wallet_uuid_ = BWallet.objects.get(user_id=user_data.id).wallet_uuid
            except Exception as e:
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST,
                                     "message": f"{mob_no} not exist"})
            token = session_create(user_data.id, "login")
            return JsonResponse({"status": "success", "data": {"user_id": user_data.id, "user_token": token,"uuid":wallet_uuid_}})
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def get_user_security_ques(request):
    try:
        question = JSONParser().parse(request)
        user_id = question["user_id"]
        # user_token = question["user_token"]
        # user_authenticate = authenticate_user(user_id, user_token)
        # if user_authenticate[0]:
        if request.method == "POST":
            try:
                questions = UserSecurityQuestion.objects.get(user_id=user_id)
                ques_ans = questions.que_data
                i = 0
                for data_ in ques_ans:
                    ques_ans[i]["ques"] = SecurityQuestion.objects.get(id=data_["ques"]).question
                    i += 1
            except Exception as e:
                ques_ans = []
            return JsonResponse({"status": settings.SUCCESS, "data": {"ques_ans": ques_ans}})
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                     "message": f"Method is not valid {request.method}"})
        # return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def user_security_question(request):
    try:
        question = JSONParser().parse(request)
        user_id = question["user_id"]
        user_token = question["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1]:
                if request.method == "POST":
                    try:
                        usersecurityques = UserSecurityQuestion.objects.get(user_id=user_id)
                        question = UserSQSerializer(usersecurityques,data=question)
                    except Exception as e:
                        question = UserSQSerializer(data=question)
                    if question.is_valid():
                        question.save(user_id=user_id)
                        populate_user_log({"user_id": user_id, "action": "Security Question Added"})
                        return JsonResponse({"status": settings.SUCCESS})
                    return JsonResponse(
                        {"status": settings.FAILED, "error_code": settings.ERROR_INVALID_DATA, "message": question.errors})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                     "message": f"Method is not valid {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


# Todo add to admin panel

@csrf_exempt
def add_avatar(request):
    if request.method == "GET":
        avatar = DefaultAvatar.objects.all()
        avatar = [{"id": avatar.id, "image": f"http://{get_current_site(request).domain}/media/{avatar.avatar}"} for avatar in
                  avatar]
        return JsonResponse({"status": settings.SUCCESS, "data":avatar})
    if request.method == "POST":
        avatar_data = DefaultAvatarForm(request.POST or None, request.FILES or None)
        if avatar_data.is_valid():
            avatar_data.save()
            return JsonResponse({"status": settings.SUCCESS})
        return JsonResponse({"status": settings.FAILED, "message": avatar_data.errors})
    return JsonResponse({"status": settings.FAILED,})


@csrf_exempt
def security_question(request):
    if request.method == "GET":
        questions = SecurityQuestion.objects.all()
        question = [{"id": question.id, "question": question.question} for question in questions]
        return JsonResponse({"status": settings.SUCCESS, "question": question})
    if request.method == "POST":
        question = JSONParser().parse(request)
        SecurityQuestion.objects.create(question=question["question"])
        return JsonResponse({"status": settings.SUCCESS, "message": "Question added Successfully"})
    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Method is not valid {request.method}"})


# Todo remove before final submission
@csrf_exempt
def delete_user(request):
    user_data = JSONParser().parse(request)
    user_id = user_data["user_id"]
    try:
        user_phone_detail.objects.filter(user_id=user_id).delete()
        UserBlock.objects.filter(user_id=user_id).delete()
        user_verification.objects.filter(user_id=user_id).delete()
        user_access_detail.objects.filter(user_id=user_id).delete()
        login_logout_info.objects.filter(user_id=user_id).delete()
        user_session_token.objects.filter(user_id=user_id).delete()
        user_avatar.objects.filter(user_id=user_id).delete()
        UserSecurityQuestion.objects.filter(user_id=user_id).delete()
        DeviceData.objects.filter(user_id=user_id).delete()
        PasswordData.objects.filter(user_id=user_id).delete()
        BWalletBalance.objects.filter(id = user_id).delete()
        TrackerInfo.objects.filter(user_id=user_id).delete()
        SavingTracker.objects.filter(user_id=user_id).delete()
        SavingAccountConfigure.objects.filter(user_id=user_id).delete()
        SavingAccount.objects.filter(user_id=user_id).delete()
        BWalletConfigure.objects.filter(user_id=user_id).delete()
        BWallet.objects.filter(user_id=user_id).delete()
        user_basic_info.objects.filter(id=user_id).delete()
        return HttpResponse("User deleted Successfully")
    except Exception as e:
        return HttpResponse(e)


@csrf_exempt
def check_sq_pin(request):
    try:
        if request.method == "POST":
           data = JSONParser().parse(request)
           user_id = data["user_id"]
           user_token = data["user_token"]
           user_authenticate = authenticate_user(user_id, user_token)
           if user_authenticate[0]:
                if user_authenticate[1]:
                   try:
                        UserSecurityQuestion.objects.get(user_id = user_id)
                        usq = 1
                   except Exception as e:
                       usq = 0
                   try:
                        wallet_tpin = BWallet.objects.get(user_id=user_id).tpin
                        if wallet_tpin != None and wallet_tpin != "null" and wallet_tpin != "" and wallet_tpin != "none":
                            wtpin = 1
                        else:
                            wtpin = 0
                   except Exception as e:
                       wtpin = 0
                   return JsonResponse({"status":settings.SUCCESS,"data":{"usq": usq,"wtpin":wtpin}})
                return JsonResponse(settings.NOT_AUTHORIZED)
           return JsonResponse(settings.NOT_AUTHENTICATED)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                             "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


@csrf_exempt
def verify_user(request):
    global acc_data
    try:
        data = JSONParser().parse(request)
        mob_no = data["contact_no"]
        acc_no = data["acc_no"]
        first_name = data["first_name"]
        last_name = data["last_name"]
        try:
            user_info = user_basic_info.objects.get(mob_no=mob_no)
            if first_name.lower() == user_info.first_name.lower() and last_name.lower() == user_info.last_name.lower():
                user_info = user_info
        except:
            user_info = []
        if user_info != []:
            recepient_response = check_recepient_acc({"receive_id":user_info.id, "acc_no":  acc_no})
            if recepient_response[0]:
                return JsonResponse({"status": settings.SUCCESS, "message": "User exists with given credential", "data": {"verified": True, "acc_uuid": recepient_response[1]}})
            return JsonResponse({"status": settings.FAILED, "message": "Invalid A/c no.", "data": {"verified": False}})
        return JsonResponse({"status": settings.FAILED, "message": "No user exists with given credential", "data": {"verified":False}})
    except Exception as e:
        return JsonResponse({"status": settings.FAILED, "message": f"{e}", "data": {"verified": False}})


@csrf_exempt
def check_update_password(request):
    try:
        with transaction.atomic():
            if request.method == "POST":
                data = JSONParser().parse(request)
                user_id = data["user_id"]
                user_token = data["user_token"]
                user_authenticate = authenticate_user(user_id, user_token)
                if user_authenticate[0]:
                    if user_authenticate[1]:
                        old_password = data["old_password"]
                        new_password = data["new_password"]
                        user_info = user_basic_info.objects.filter(id=user_id)
                        user_password = user_info[0].password
                        if check_password(old_password,user_password):
                            user_info.update(password=make_password(new_password))
                            logging.info(f"Password change for user with email {user_info[0].email}")
                            PasswordData.objects.create(password=user_info[0].password, user_id=user_id)
                            populate_user_log({"user_id": user_id, "action": "Password Checked and updated"})
                            return JsonResponse({"status": settings.SUCCESS, "message": "Password updated successfully"})
                        return JsonResponse({"status": settings.FAILED,"error_code":settings.ERROR_VALUE_NOT_MATCH, "message": "Given Password is wrong"})
                    return JsonResponse(settings.NOT_AUTHORIZED)
                return JsonResponse(settings.NOT_AUTHENTICATED)
                    # send_mail("Password change", f"Your Password Change successfully.", settings.EMAIL_HOST_USER, (user_email,),fail_silently=False)
            return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST, "message": f"Method is not valid {request.method}"})
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})

@csrf_exempt
def user_notify(request):
    try:
        data = JSONParser().parse(request)
        user_id = data["user_id"]
        user_token = data["user_token"]
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1]:
                if request.method == "POST":
                    notification_on = data["notification_on"]
                    email_notify = "Notification set successfully"
                    email = ""
                    if "Email" in notification_on:
                        try:
                            email = user_basic_info.objects.get(id=user_id).email
                        except:
                            email = ""
                    if email == "null" or email==None or email == "":
                        email_notify = "Notification set successfully except Email"
                        if len(notification_on) > 1:
                            notification_on.pop("Email")
                        else:
                            notification_on = ["SMS"]
                    user_notify = UserNotificationChoice.objects.filter(user_id=user_id)
                    if user_notify.exists():
                        user_notify.update(notification_on=notification_on)
                    else:
                        UserNotificationChoice.objects.create(user_id=user_id, notification_on=notification_on)
                    populate_user_log({"user_id": user_id, "action": f"User set notification on {notification_on}"})
                    return JsonResponse({"status": settings.SUCCESS, "message": email_notify})
                elif request.method == "PUT":
                    try:
                        user_notify = UserNotificationChoice.objects.get(user_id=user_id).notification_on
                    except:
                        user_notify = ["SMS",]
                    return JsonResponse({"status": settings.SUCCESS, "data": {"notify_via":user_notify}})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                 "message": f"Method is not valid {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})

@csrf_exempt
def notification_view(request):
    try:
        data = JSONParser().parse(request)
        user_id = data.get("user_id")
        user_token = data.get("user_token")
        user_authenticate = authenticate_user(user_id, user_token)
        if user_authenticate[0]:
            if user_authenticate[1]:
                if request.method == "POST":
                    page = data.get("page")
                    offset = data.get("offset")
                    if page == None:
                        page = 1
                    if offset == None:
                        offset = 8
                    user_notification = UserNotification.objects.filter(user_id=user_id).exclude(status="deleted")
                    notification = [{"id": notification.id, "title": notification.title, "message": notification.message, "status":notification.status} for notification in user_notification]
                    notification = pagination(txn_list = notification, page=page, offset=offset)
                    return JsonResponse({"status": settings.SUCCESS, "data": {"notification": notification}})
                elif request.method == "PUT":
                    notification_id = data.get("notification_id")
                    if notification_id != None:
                        try:
                            notification = UserNotification.objects.get(id=notification_id, user_id=user_id)
                        except:
                            return JsonResponse({"status": settings.FAILED, "message": "No data exist", "error_code":settings.ERROR_NOT_EXIST})
                        title = notification.title
                        message = notification.message
                        UserNotification.objects.filter(id=notification_id, user_id=user_id).update(status="read")
                        return JsonResponse({"status": settings.SUCCESS, "data": {"title": title, "message": message}})
                    return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_NOT_EXIST, "message": "Data Not Found", "data": {}})
                elif request.method == "PATCH":
                    notification_id = data.get("notification_id")
                    status = data.get("notification_status")
                    status_choice = ["read", "delete"]
                    if status in status_choice:
                        if notification_id != None:
                            notification = UserNotification.objects.filter(id=notification_id, user_id=user_id)
                            if notification.exists():
                                notification.update(status=status)
                                return JsonResponse({"status": settings.SUCCESS, "message": f"{status} Successfully"})
                            return JsonResponse({"status": settings.FAILED, "message": "No data exist",
                                                 "error_code": settings.ERROR_NOT_EXIST})
                        return JsonResponse({"status": settings.FAILED, "message": "No data exist", "error_code": settings.ERROR_NOT_EXIST})
                    return JsonResponse({"status": settings.FAILED, "message": "Invalid Choice", "error_code": settings.ERROR_VALUE_NOT_MATCH})
                return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_INVALID_REQUEST,
                                     "message": f"Method is not valid {request.method}"})
            return JsonResponse(settings.NOT_AUTHORIZED)
        return JsonResponse(settings.NOT_AUTHENTICATED)
    except Exception as e:
        logging.error(e)
        return JsonResponse({"status": settings.FAILED, "error_code": settings.ERROR_ERROR_UNKNOWN, "message": f"Unknown error \n {e}"})


def data_not_found(request, exception):
    return JsonResponse({"status": settings.FAILED, "message": "Not Found"})



