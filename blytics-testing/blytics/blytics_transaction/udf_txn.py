from django.conf import settings
from django.contrib.sites.shortcuts import get_current_site
from requests import request
from .models import *
import calendar
import requests
from datetime import datetime
from udf.udf import datetime_difference
from django.db.models import F, Q
from blytics_user.models import user_basic_info, user_avatar, DefaultAvatar, user_phone_detail
from general_purpose.notification import send_notification
from blytics_account.models import SavingAccount, CurrentAccount, BWallet, LinkedAccount, BWalletConfigure,CurrentAccountConfigure, LinkedAccountConfigure, SavingAccountConfigure


def balance_check(Buuid_sent, amount, chargeable, user_id):
    if Buuid_sent.startswith('BSAV'):
        account_data = SavingAccount.objects.filter(acc_uuid=Buuid_sent, user_id=user_id)
        if account_data.exists():
            account_data = account_data[0]
            config_data = SavingAccountConfigure.objects.get(saving_id=account_data.id)
            withdraw_date = account_data.withdraw_date
            balance_data = BSavingBalance.objects.get(saving_id=account_data)
            dif = datetime_difference(datetime.today().date(), withdraw_date)
            if config_data.is_active == True and config_data.is_expire != True:
                if withdraw_date <= datetime.today().date() or chargeable:
                    amount_check = amount
                    if chargeable:
                        amount_check += 10
                    if amount_check <= balance_data.balance:
                        return True, balance_data.id, withdraw_date
                    return False, 'Not sufficient amount'
                return False, f'{dif.days} days remain to get account mature'
            return False, 'Account deactivated'
        return False, "No data exists with given uuid"
    elif Buuid_sent.startswith('BCUR'):
        account_data = CurrentAccount.objects.filter(acc_uuid=Buuid_sent, user_id=user_id)
        if account_data.exists():
            account_data = account_data[0]
            config_data = CurrentAccountConfigure.objects.get(current_id=account_data.id)
            balance_data = BCurrentBalance.objects.get(current_id=account_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                if amount <= balance_data.balance:
                    return True, balance_data.id, config_data.round_up_saving
                return False, 'Not sufficient amount'
            return False, "Account deactivated"
        return False, "No data exists with given uuid"
    elif Buuid_sent.startswith('BWAL'):
        account_data = BWallet.objects.filter(wallet_uuid=Buuid_sent, user_id=user_id)
        if account_data.exists():
            account_data = account_data[0]
            config_data = BWalletConfigure.objects.get(wallet_id=account_data.id)
            balance_data = BWalletBalance.objects.get(wallet_id=account_data.id)
            if config_data.is_active == True and config_data.is_expired != True:
                if amount <= balance_data.balance:
                    return True, balance_data.id
                return False, 'Not sufficient amount'
            return False, "Account deactivated"
        return False, "No data exists with given uuid"
    elif Buuid_sent.startswith('BLIN'):
        account_data = LinkedAccount.objects.filter(acc_uuid=Buuid_sent, user_id=user_id)
        if account_data.exists():
            account_data = account_data[0]
            config_data = LinkedAccountConfigure.objects.get(linked_id=account_data.id)
            balance_data = BLinkedBalance.objects.get(BLinked_id=account_data.id)
            day_today = calendar.day_name[datetime.weekday(datetime.today())]
            if day_today in config_data.accessible_days['days'] or config_data.accessible_days['days'] == "all":
                if config_data.is_active == True and config_data.is_expire != True:
                    if amount <= balance_data.balance:
                        return True, balance_data.id
                    return False, 'Not sufficient amount'
                return False, "Account deactivated"
            return False, f"Accessible days are {config_data.accessible_days['days']}"
        return False, "No data exists with given uuid"
    return False, "Given Credential  Is Wrong"


def credit_recepient(data):
    acc_id = data['acc_id']
    user_id = data['user_id']
    acc_uuid = data['receive_uuid']
    user_mobile_data = user_phone_detail.objects.get(user_id=user_id)
    if acc_uuid.startswith('BSAV'):
        acc_data = SavingAccount.objects.get(user_id = user_id,id=acc_id, acc_uuid=acc_uuid)
        config_data = SavingAccountConfigure.objects.get(user_id = user_id, saving_id=acc_data.id)
        if config_data.is_active == True and config_data.is_expire != True:
            BSavingBalance.objects.filter(user_id = user_id, saving_id=acc_data.id).update(
                balance=F('balance') + data['amount'])
            send_notification({"title":"Amount Credited", "message":f"{ data['amount']} Sent by {data['user_sent']} to Saving Account ", "token":user_mobile_data.device_token, "user_id":user_id})
            return True, user_id, acc_data.acc_uuid
        return False, user_id, acc_data.acc_uuid, "Might user has deactivated account"
    elif acc_uuid.startswith('BCUR'):
        acc_data = CurrentAccount.objects.get(user_id = user_id,id=acc_id, acc_uuid=acc_uuid)
        config_data = CurrentAccountConfigure.objects.get(user_id = user_id, current_id=acc_data.id)
        if config_data.is_active == True and config_data.is_expire != True:
            BCurrentBalance.objects.filter(user_id=user_id, current_id=acc_data.id).update(
                balance=F('balance') + data['amount'])
            send_notification({"title":"Amount Credited", "message":f"{ data['amount']} Sent by {data['user_sent']} to Current Account ", "token":user_mobile_data.device_token,"user_id":user_id})
            return True, user_id, acc_data.acc_uuid
        return False, user_id, acc_data.acc_uuid, "Might user has deactivated account"
    elif acc_uuid.startswith('BWAL'):
        acc_data = BWallet.objects.get(user_id = user_id,id=acc_id, wallet_uuid=acc_uuid)
        config_data = BWalletConfigure.objects.get(user_id = user_id, wallet_id=acc_data.id)
        if config_data.is_active == True and config_data.is_expired != True:
            BWalletBalance.objects.filter(user_id = user_id, wallet_id=acc_id).update(
                balance=F('balance') + data['amount'])
            send_notification({"title":"Amount Credited", "message":f"{ data['amount']} Sent by {data['user_sent']} to Wallet ", "token":user_mobile_data.device_token,"user_id":user_id})
            return True, user_id, acc_data.wallet_uuid
        return False, user_id, acc_data.wallet_uuid, "Might user has deactivated account"
    elif acc_uuid.startswith('BLIN'):
        acc_data = LinkedAccount.objects.get(id=acc_id, acc_uuid=acc_uuid)
        config_data = LinkedAccountConfigure.objects.get(id=acc_id, linked_id=acc_data.id)
        if config_data.is_active == True and config_data.is_expire != True:
            BLinkedBalance.objects.filter( balance_id=acc_data.id).update(
                balance=F('balance') + data['amount'])
            send_notification({"title":"Amount Credited", "message":f"{ data['amount']} Sent by {data['user_sent']} to Linked Account ", "token":user_mobile_data.device_token})
            return True, user_id, acc_data.acc_uuid
        return False, user_id, acc_data.acc_uuid, "Might user has deactivated account"
    return False, user_id, acc_uuid, "Given Credential Of Recepient Is Incorrect"


def debit_amount(data):
    user_id = data.get("user_id")
    acc_uuid = data.get("acc_uuid")
    chargeable = data.get("chargeable")
    balance_id = data.get("balance_id")
    amount = data.get("amount")
    txn_status = (False, "Failed")
    if acc_uuid.startswith("BSAV"):
        charged_amount = 0
        if chargeable:
            user_mobile_data = user_phone_detail.objects.get(user_id=user_id)
            charged_amount = 10
            userCharges.objects.create(charge_for="Saving Transaction before maturity.", charged_amount=charged_amount,
                                       user_id=user_id)
            send_notification({"title": "Amount Credited",
                               "message": f"{charged_amount} NGN charged for txn before maturity.",
                               "token": user_mobile_data.device_token,
                               "user_id": user_id})

        BSavingBalance.objects.filter(user_id=user_id, id=balance_id).update(balance=F("balance")-(amount+charged_amount))
        txn_status = (True, 'success')
    elif acc_uuid.startswith("BCUR"):
        BCurrentBalance.objects.filter(user_id=user_id, id=balance_id).update(balance=F("balance")-amount)
        txn_status = (True, 'success')
    elif acc_uuid.startswith("BWAL"):
        BWalletBalance.objects.filter(user_id=user_id, id=balance_id).update(balance=F("balance")-amount)
        txn_status = (True, 'success')
    elif acc_uuid.startswith("BLIN"):
        BLinkedBalance.objects.filter(user_id=user_id, id=balance_id).update(balance=F("balance")-amount)
        txn_status = (True, 'success')
    return txn_status




def get_default_account(data):
    user_id = data["user_id"]
    account_detail = CurrentAccount.objects.filter(user_id=user_id)
    if account_detail.exists():
        for acc_conf in account_detail:
            if acc_conf.is_default:
                return {"user_id":user_id,"acc_id":acc_conf.id, "receive_uuid":acc_conf.acc_uuid}
    account_detail = SavingAccount.objects.filter(user_id=user_id)
    if account_detail.exists():

        for acc_conf in account_detail:
            if acc_conf.is_default:
                return {"user_id":user_id,"acc_id":acc_conf.id, "receive_uuid":acc_conf.acc_uuid}
    account_detail = BWallet.objects.filter(user_id=user_id)
    if account_detail.exists():
        for acc_conf in account_detail:
                return {"user_id":user_id,"acc_id":acc_conf.id, "receive_uuid":acc_conf.wallet_uuid}


def check_recepient(data):
    default_account_list = [True]
    for received_user_data in data:
        receive_phone_no = int(received_user_data["receive_phone_no"])
        try:
            user_info = user_basic_info.objects.get(mob_no=receive_phone_no)
            default_account_list.append(get_default_account({"user_id": user_info.id}))
        except:
            default_account_list = [False]
    return default_account_list




def check_transaction(user_data):
    user_id = user_data["user_id"]
    acc_uuid = user_data["acc_uuid"]
    debited_amount_list = [
        InternalTransactions.objects.filter(user_sent_id=user_id, txn_status=settings.TXN_SUCCESS, uuid_sent=acc_uuid),
        ExternalTransactions.objects.filter(Buser_id=user_id, txn_type="Debit",
                                            txn_status="successful", Buuid=acc_uuid)
    ]
    credited_amount_list = [
        InternalTransactions.objects.filter(user_received_id=user_id, txn_status=settings.TXN_SUCCESS,
                                            uuid_received=acc_uuid),
        ExternalTransactions.objects.filter(Buser_id=user_id, txn_type="Credit",
                                            txn_status="successful", Buuid=acc_uuid)
    ]
    total_amount_debited = 0
    total_amount_credited = 0
    user_credit_detail_list = []
    for credited_amount in credited_amount_list:
        for credit_amount in credited_amount:
            user_credit_detail_dict = {}
            if credit_amount.__class__.__name__ == "InternalTransactions":
                user_detail = user_basic_info.objects.get(id=credit_amount.user_sent_id)
                try:
                    user_image_detail = user_avatar.objects.get(user_id=user_detail.id)
                    if user_image_detail.updated == "avatar_default":
                        user_image = DefaultAvatar.objects.get(id=user_image_detail.avatar_id).avatar
                    elif user_image_detail.updated == "avatar_image":
                        user_image = user_image_detail.avatar_image
                    user_credit_detail_dict[
                        "user_image"] = f"http://{get_current_site(request).domain}/media/{user_image}"
                except:
                    user_credit_detail_dict["user_image"] = ""
                user_credit_detail_dict["user_name"] = f"{user_detail.first_name} {user_detail.last_name}"
            elif credit_amount.__class__.__name__ == "ExternalTransactions":
                user_credit_detail_dict["user_name"] = f"{credit_amount.Euser['name']}"
                user_credit_detail_dict["bank_acc"] = f"{credit_amount.Euser['account_no']}"
            user_credit_detail_dict["amount"] = credit_amount.txn_amount
            user_credit_detail_dict["currency"] = credit_amount.currency
            user_credit_detail_dict["date"] = credit_amount.txn_datetime
            user_credit_detail_dict["type"] = "Credit"
            user_credit_detail_list.append(user_credit_detail_dict)
    user_debit_detail_list = []
    for debit_amount in debited_amount_list:
        for debit_amount in debit_amount:
            user_debit_detail_dict = {}
            if debit_amount.__class__.__name__ == "InternalTransactions":
                user_detail = user_basic_info.objects.get(id=debit_amount.user_sent_id)
                try:
                    user_image_detail = user_avatar.objects.get(user_id=user_detail.id)
                    if user_image_detail.updated == "avatar_default":
                        user_image = DefaultAvatar.objects.get(id=user_image_detail.avatar_id).avatar
                    elif user_image_detail.updated == "avatar_image":
                        user_image = user_image_detail.avatar_image
                    user_debit_detail_dict[
                        "user_image"] = f"http://{get_current_site(request).domain}/media/{user_image}"
                except:
                    user_debit_detail_dict["user_image"] = ""
                user_debit_detail_dict["user_name"] = f"{user_detail.first_name} {user_detail.last_name}"
            elif debit_amount.__class__.__name__ == "ExternalTransactions":
                user_debit_detail_dict["user_name"] = f"{debit_amount.Euser['name']}"
                user_debit_detail_dict["bank_acc"] = f"{debit_amount.Euser['account_no']}"
            user_debit_detail_dict["amount"] = debit_amount.txn_amount
            user_debit_detail_dict["currency"] = debit_amount.currency
            user_debit_detail_dict["date"] = debit_amount.txn_datetime
            user_debit_detail_dict["type"] = "Debit"
            user_debit_detail_list.append(user_debit_detail_dict)
    for debited_amount in debited_amount_list:
        for debit in debited_amount:
            total_amount_debited += debit.txn_amount
    for credited_amount in credited_amount_list:
        for credit in credited_amount:
            total_amount_credited += credit.txn_amount
    return total_amount_credited - total_amount_debited, user_credit_detail_list, user_debit_detail_list


def get_balance(user_id, acc_uuid):
    try:
        acc_balance = ""
        if acc_uuid.startswith('BSAV'):
            acc_data = SavingAccount.objects.get(user_id=user_id, acc_uuid=acc_uuid)
            acc_balance = BSavingBalance.objects.get(user_id=acc_data.user_id, saving_id=acc_data.id).balance
        elif acc_uuid.startswith('BCUR'):
            acc_data = CurrentAccount.objects.get(user_id=user_id, acc_uuid=acc_uuid)
            acc_balance = BCurrentBalance.objects.get(user_id=acc_data.user_id, current_id=acc_data.id).balance
        elif acc_uuid.startswith('BWAL'):
            acc_data = BWallet.objects.get(user_id=user_id, wallet_id=acc_uuid)
            acc_balance = BWalletBalance.objects.get(user_id=acc_data.user_id, wallet_id=acc_data.id).balance
        elif acc_uuid.startswith('BLIN'):
            acc_data = LinkedAccount.objects.get(user_id=user_id, acc_uuid=acc_uuid)
            acc_balance = BLinkedBalance.objects.get(user_id=acc_data.user_id, linked_id=acc_data.id).balance
        return acc_balance
    except:
        pass


def check_recepient_acc(data):
    try:
        user_id = data['receive_id']
        acc_no = data['acc_no']
        if str(acc_no).startswith('11'):
            acc_data = SavingAccount.objects.get(acc_no=acc_no, user_id=user_id)
            config_data = SavingAccountConfigure.objects.get(user_id=user_id, saving_id=acc_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                return True, acc_data.acc_uuid
            return False, ""
        elif str(acc_no).startswith('31'):
            acc_data = CurrentAccount.objects.get(acc_no=acc_no, user_id=user_id)
            config_data = CurrentAccountConfigure.objects.get(user_id=user_id, current_id=acc_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                return True, acc_data.acc_uuid
            return False, ""
        elif str(acc_no).startswith('71'):
            acc_data = BWallet.objects.get(wallet_id=acc_no, user_id=user_id)
            config_data = BWalletConfigure.objects.get(user_id=user_id, saving_id=acc_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                return True, acc_data.wallet_uuid
            return False, ""
        elif str(acc_no).startswith('51'):
            acc_data = LinkedAccount.objects.get(acc_no=acc_no, user_id=user_id)
            config_data = LinkedAccountConfigure.objects.get(user_id=user_id, saving_id=acc_data.id)
            if config_data.is_active == True and config_data.is_expire != True:
                return True, acc_data.acc_uuid
            return False, ""
        return False
    except Exception as e:
        return False, ""


def get_all_txn(data: dict):
    user_id = data["user_id"]
    all_txn_list = [
        InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id)),
        ExternalTransactions.objects.filter(Buser_id=user_id)
    ]
    return all_txn_list


def filter_txn_month(data: dict):
    month = data["month"]
    user_id = data["user_id"]
    month_txn = [
        InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                            txn_datetime__month=month),
        ExternalTransactions.objects.filter(Buser_id=user_id, txn_datetime__month=month)
    ]
    return month_txn


def filter_txn_status(data: dict):
    txn_status = data["txn_status"]
    user_id = data["user_id"]
    txn_status_filter = [InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                             txn_status__icontains=txn_status.lower()),
                         ExternalTransactions.objects.filter(Buser_id=user_id, txn_status__icontains=txn_status.lower())]

    return txn_status_filter


def filter_txn_type(data: dict):
    txn_type = data["txn_type"]
    user_id = data["user_id"]
    txn_type_list = []
    if txn_type.lower() == "debit":
        txn_type_list = [
            InternalTransactions.objects.filter(user_sent_id=user_id),
            ExternalTransactions.objects.filter(Buser_id=user_id, txn_type="Debit", )
        ]
    elif txn_type.lower() == "credit":
        txn_type_list = [
            InternalTransactions.objects.filter(user_received_id=user_id),
            ExternalTransactions.objects.filter(Buser_id=user_id, txn_type="Credit", )
        ]
    return txn_type_list


def filter_txn_account_type(data: dict):
    user_account_type = data["account"]
    user_id = data["user_id"]
    txn_acc_list = []
    internal_txn_list = []
    external_txn_list = []
    if "current" in user_account_type:
        internal_txn_list.extend([
            InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                Q(uuid_received__startswith="BCUR") | Q(
                                                    uuid_sent__startswith="BCUR"))])
        external_txn_list.extend([ExternalTransactions.objects.filter(Buser_id=user_id, Buuid__startswith="BCUR")])

    if "wallet" in user_account_type:
        internal_txn_list.extend([
            InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                Q(uuid_received__startswith="BWAL") | Q(
                                                    uuid_sent__startswith="BWAL"))])
        external_txn_list.extend([ExternalTransactions.objects.filter(Buser_id=user_id, Buuid__startswith="BWAL", )
        ])
    if "saving" in user_account_type:
        internal_txn_list.extend([
            InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                Q(uuid_received__startswith="BSAV") | Q(uuid_sent__startswith="BSAV"))])
        external_txn_list.extend([ExternalTransactions.objects.filter(Buser_id=user_id, Buuid__startswith="BSAV", )
        ])
    if "linked" in user_account_type:
        internal_txn_list.extend([
            InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                Q(uuid_received__startswith="BLIN") | Q(
                                                    uuid_sent__startswith="BLIN"))])
        external_txn_list.extend([ExternalTransactions.objects.filter(Buser_id=user_id, Buuid__startswith="BLIN", )
        ])
    txn_acc_list.append(internal_txn_list)
    txn_acc_list.append(external_txn_list)
    return txn_acc_list


def filter_txn_bank(data: dict):
    user_id = data["user_id"]
    bank_type = data["bank_type"]
    bank_txn = []
    if bank_type == "internal":
        bank_txn = [InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id), )]
    elif bank_type == "external":
        bank_txn = [ExternalTransactions.objects.filter(Buser_id=user_id)]
    return bank_txn


def filter_txn_uuid(data: dict):
    user_id = data["user_id"]
    acc_uuid = data["acc_uuid"]
    uuid_txn_list = [
                        InternalTransactions.objects.filter(Q(user_sent_id=user_id) | Q(user_received_id=user_id),
                                                            Q(uuid_sent=acc_uuid) | Q(uuid_received=acc_uuid)),
                        ExternalTransactions.objects.filter(Buser_id=user_id, Buuid=acc_uuid)
                      ]
    return uuid_txn_list


def filter_txn_transact_user_id(data: dict):
    user_transact_id = data.get("transact_user_id")
    all_txn_list = [
        InternalTransactions.objects.filter(Q(user_sent_id=user_transact_id) | Q(user_received_id=user_transact_id)),
                    ]
    return all_txn_list


def txn_user_detail(data: dict):
    global user_detail, avatar_url
    user_id = int(data["user_id"])
    txn_list = data["txn_list"]
    current_url = data.get("current_url")
    uuid = data.get("uuid")
    txn_list_send = []
    total_charges = 0
    amount_sent = 0
    amount_receive = 0
    for txn in txn_list:
        txn_dict = {}
        if txn.__class__.__name__ == "InternalTransactions":
            txn_dict["bank_type"] = "Internal"
            if int(txn.user_sent_id) == int(user_id) and int(user_id) != int(txn.user_received_id):
                user_detail = user_basic_info.objects.get(id=txn.user_received_id)
                txn_dict["type"] = "Debit"
                total_charges += txn.charges
                txn_dict["uuid"] = txn.uuid_sent
                txn_dict["user_id"] = user_detail.id
                if txn.txn_status.lower() != "failed":
                    amount_sent += txn.txn_amount
            elif int(txn.user_received_id) == int(user_id) and int(txn.user_sent_id) != int(user_id):
                user_detail = user_basic_info.objects.get(id=txn.user_sent_id)
                txn_dict["type"] = "Credit"
                txn_dict["user_id"] = user_detail.id
                txn_dict["uuid"] = txn.uuid_received
                if txn.txn_status.lower() != "failed":
                    amount_receive += txn.txn_amount
            elif int(txn.user_received_id) == user_id and int(txn.user_sent_id) == user_id:
                user_detail = user_basic_info.objects.get(id=user_id)
                if str(uuid) == txn.uuid_received:
                    txn_dict["type"] = "Credit"
                else:
                    txn_dict["type"] = "Debit"
                txn_dict["uuid"] = txn.uuid_sent
                txn_dict["user_id"] = user_detail.id
            txn_dict["user_name"] = f"{user_detail.first_name} {user_detail.last_name}"
            user_mobile_detail = user_phone_detail.objects.get(user_id=user_detail.id)
            txn_dict["mob_no"] = user_mobile_detail.mob_no
            try:
                user_avatar_ = user_avatar.objects.get(user_id=user_detail.id)
                if user_avatar_.updated == "avatar_image":
                    avatar_url = f"http://{current_url}/media/{user_avatar_.avatar_image}"
                elif user_avatar_.updated == "avatar_default":
                    default_avatar_id = user_avatar_.avatar_id
                    avatar_image = DefaultAvatar.objects.get(id=default_avatar_id).avatar
                    avatar_url = f"http://{current_url}/media/{avatar_image}"
            except:
                avatar_url = ""
            txn_dict["image_url"] = avatar_url
        elif txn.__class__.__name__ == "ExternalTransactions":
            txn_dict["bank_type"] = "External"
            txn_dict["user_name"] = f"{txn.Euser['accountname']}"
            txn_dict["bank_acc"] = f"{txn.Euser['accountnumber']}"
            txn_dict["type"] = txn.txn_type
            txn_dict["uuid"] = txn.Buuid
            if txn.txn_status.lower() != "failed":
                if txn.txn_type.lower() == "credit":
                    amount_receive += txn.txn_amount
                elif txn.txn_type.lower() == "debit":
                    amount_sent += txn.txn_amount
        txn_dict["amount"] = txn.txn_amount
        txn_dict["currency"] = txn.currency
        txn_dict["txn_id"] = txn.txn_id
        txn_dict["status"] = txn.txn_status
        txn_dict["date"] = txn.txn_datetime.strftime("%d-%m-%Y %H:%M")
        txn_list_send.append(txn_dict)
    return list(reversed(txn_list_send)), amount_receive, amount_sent, total_charges


def pagination(**kwargs):
    txn_list_ = kwargs["txn_list"][0]
    page = int(kwargs["page"])
    offset = int(kwargs["offset"])
    txn_list_length = len(txn_list_)
    i = 0
    sub_list = []
    final_list = []
    data_remaining = txn_list_length
    for txn in txn_list_:
        sub_list.append(txn)
        if len(sub_list) == offset:
            final_list.append(sub_list)
            sub_list = []

        if i == txn_list_length - 1:
            final_list.append(sub_list)
            sub_list = []
        i += 1
    if len(final_list) < page:
        final_list = []
    else:
        final_list = final_list[page - 1]
    data_remaining -= page * offset
    data_remaining = data_remaining if data_remaining > 0 else 0
    return {"total_data": len(txn_list_), "data_remaining": data_remaining, "final_list": final_list}


def get_account_detail(data: dict):
    user_id = data["user_id"]
    uuid = data["uuid"]
    global acc_data
    try:
        if uuid.startswith("BSAV"):
            acc_data = SavingAccount.objects.get(user_id=user_id, acc_uuid = uuid)
        if uuid.startswith("BCUR"):
            acc_data = CurrentAccount.objects.get(user_id=user_id, acc_uuid=uuid)
        if uuid.startswith("BWAL"):
            acc_data = BWallet.objects.get(user_id=user_id, wallet_uuid=uuid)
        if uuid.startswith("BLIN"):
            acc_data = LinkedAccount.objects.get(Q(created_for_id = user_id)|Q(created_by_id=user_id), acc_uuid = uuid)
        return acc_data
    except:
        acc_data = []
    return acc_data


def get_frequent_payee(txn_list):
    payee_dict = {}
    frequent_payee_list = []
    for txn_data in txn_list:
        bank_account = txn_data.get("bank_acc")
        transact_user_id =txn_data.get("user_id")
        if transact_user_id != None:
            if payee_dict.get(transact_user_id) is not None:
                pass
            else:
                payee_dict[transact_user_id] = [txn_data]
                frequent_payee_list.append(txn_data)
        elif bank_account != None:
            if payee_dict.get(bank_account) is not None:
                pass
            else:
                payee_dict[bank_account] = [txn_data]
                frequent_payee_list.append(txn_data)

    return frequent_payee_list, len(frequent_payee_list)


def fetch_balance(data):
    try:
        buuid = data.get("acc_uuid")
        user_id = data.get("user_id")
        balance = 0
        if buuid.startswith('BSAV'):
            account_data = SavingAccount.objects.get(acc_uuid=buuid, user_id=user_id)
            balance_data = BSavingBalance.objects.get(saving_id=account_data, user_id=user_id)
            balance = balance_data.balance
        elif buuid.startswith('BCUR'):
            account_data = CurrentAccount.objects.get(acc_uuid=buuid, user_id=user_id)
            balance_data = BCurrentBalance.objects.get(current_id=account_data.id, user_id=user_id)
            balance = balance_data.balance
        elif buuid.startswith('BWAL'):
            account_data = BWallet.objects.get(wallet_uuid=buuid, user_id=user_id)
            balance_data = BWalletBalance.objects.get(wallet_id=account_data.id, user_id=user_id)
            balance = balance_data.balance
        elif buuid.startswith('BLIN'):
            account_data = LinkedAccount.objects.get(acc_uuid=buuid, user_id=user_id)
            balance_data = BLinkedBalance.objects.get(BLinked_id=account_data.id, user_id=user_id)
            balance = balance_data.balance
        return int(balance)
    except:
        return "Invalid"


def in_charge(Buuid_sent, amount, user_id):
    account_data = SavingAccount.objects.filter(acc_uuid=Buuid_sent, user_id=user_id)
    if account_data.exists():
        account_data = account_data[0]
        config_data = SavingAccountConfigure.objects.get(saving_id=account_data.id)
        balance_data = BSavingBalance.objects.get(saving_id=account_data)
        balance = balance_data.balance + 10
        if config_data.is_active == True and config_data.is_expire != True:
            if balance > amount:
                amount = balance - 10
                return amount,
            return False, 'Not sufficient amount'
        return False, "Account deactivated"


def ex_charge():
    pass
