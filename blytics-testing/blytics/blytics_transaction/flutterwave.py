from django.http import JsonResponse
from rest_framework.parsers import JSONParser
from django.views.decorators.csrf import csrf_exempt
import datetime


@csrf_exempt
def flutter_wave_card_authenticate(request):
    authenticate_data = JSONParser().parse(request)
    card_auth = {"status": "success","message": "Charge Complete","data": {"data": {"responsecode": "00","responsemessage": "successful"},"tx": {
            "id": 12935,
            "txRef": "Ghshsh",
            "orderRef": "URF_1501241077083_3844735",
            "flwRef": "FLW-MOCK-a71d1de9130a1e221720ef52456943e5",
            "redirectUrl": "",
            "device_fingerprint": "N/A",
            "settlement_token": 'null',
            "cycle": "one-time",
                    "amount": "",
                    "charged_amount": "",
                    "appfee": 0,
                    "merchantfee": 0,
                    "merchantbearsfee": 0,
                    "chargeResponseCode": 00,
                    "chargeResponseMessage": "Success-Pending-otp-validation",
                    "authModelUsed": "PIN",
                    "currency": "NGN",
                    "IP": "",
                    "narration": "FLW-PBF CARD Transaction ",
                    "status": "successful",
                    "vbvrespmessage": "successful",
                    "authurl": "http://flw-pms-dev.eu-west-1.elasticbeanstalk.com/mockvbvpage?ref=FLW-MOCK-a71d1de9130a1e221720ef52456943e5&code=00&message=Approved. Successful",
                    "vbvrespcode": "00",
                    "acctvalrespmsg": 'null',
                    "acctvalrespcode": 'null',
                    "paymentType": "card",
                    "paymentId": "2",
                    "fraud_status": "ok",
                    "charge_type": "normal",
                    "is_live": 0,
                    "createdAt": "2017-07-28T11:24:37.000Z",
                    "updatedAt": "2017-07-28T13:42:20.000Z",
                    "deletedAt": 'null',
                    "customerId": 85,
                    "AccountId": 134,
                    "customer": {
                        "id": 85,
                        "phone": 'null',
                        "fullName": "Anonymous customer",
                        "customertoken": 'null',
                        "email": "user@example.com",
                        "createdAt": "2017-01-24T08:09:05.000Z",
                        "updatedAt": "2017-01-24T08:09:05.000Z",
                        "deletedAt": 'null',
                        "AccountId": 134
                    },
                    "chargeToken": {
                        "user_token": "1b7d7",
                        "embed_token": "flw-t0-fcebba188b33ecc6a3dca944a638e28f-m03k"
                    }
                }
            }
        }
    return JsonResponse(card_auth)


@csrf_exempt
def flutter_wave_card_payment(request):
    txn_done = JSONParser().parse(request)
    amount = txn_done['amount']
    return JsonResponse({"status": 'success', 'amount': amount})


@csrf_exempt
def init_transaction(request):
    authenticate_data = JSONParser().parse(request)
    init_response = {"status": "success", "message": "TRANSFER-CREATED",
                     "data": {"id": 542, "account_number": "0690000044", "bank_code": "044",
                              "fullname": "Mercedes Daniel", "date_created": "2018-06-06T10:56:12.000Z",
                              "currency": "NGN", "amount": authenticate_data['amount'], "fee": 0, "status": "NEW",
                              "reference": "rave-transfer-1528159847480966", "narration": "New transfer",
                              "complete_message": "", "requires_approval": 0, "is_approved": 1,
                              "bank_name": "ACCESS BANK NIGERIA"
                              }
                     }
    return JsonResponse(init_response)


@csrf_exempt
def authenticate_bank_account(request):
    data = JSONParser().parse(request)
    data_send = {
    "status": "success",
    "message": "ACCOUNT RESOLVED",
    "data": {
        "data": {
            "responsecode": "RN0",
            "accountnumber": data.get("recipientaccount"),
            "accountname": "Shiv",
            "responsemessage": "Valid Account!",
            "phonenumber": "772804628",
            "uniquereference": "1583918466533-202",
            "internalreference": "809",
            "destbankcode": data.get("destbankcode")
        },
        "status": "success"
    }
}
    return JsonResponse({"status": "success", "data": data_send})



# transfer_init = { "account_bank": "", "account_no": "", "recepient": "", "amount": "", "currency": "NGN",
#                  "seckey": "", "beneficiary_name": "", "destination_branch_code": ""
#                 }


# card_txn = {
#   "PBFPubKey": "FLWPUBK-4e581ebf8372cd691203b27227e2e3b8-X",
#   "cardno": "5438898014560229",
#   "cvv": "890",
#   "expirymonth": "09",
#   "expiryyear": "19",
#   "currency": "NGN",
#   "country": "NG",
#   "amount": "10",
#   "email": "user@gmail.com",
#   "phonenumber": "0902620185",
#   "firstname": "temi",
#   "lastname": "desola",
#   "IP": "355426087298442",
#   "txRef": "MC-",
#   "meta": [{'metaname': "flightID", 'metavalue': "123949494DC"}],
#   "redirect_url": "https://rave-webhook.herokuapp.com/receivepayment",
#   "device_fingerprint": "69e6b7f0b72037aa8428b70fbe03986c"
# }

