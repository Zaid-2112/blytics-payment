import uuid
from django.contrib.sites.shortcuts import get_current_site
from django.db import models
from blytics_account.models import *
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.db.models import JSONField
import qrcode
from io import BytesIO
from django.core.files import File
from PIL import Image, ImageDraw
import base64
import json
from blytics_user.models import user_avatar, DefaultAvatar
from requests import request


request_status_choices = [(0, "requested"), (1, "accepted"), (2, "decline")]


class BSavingBalance(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    balance = models.DecimalField(max_digits=60, decimal_places=4, default=0)
    saving = models.OneToOneField(SavingAccount, on_delete=models.DO_NOTHING)
    currency = models.CharField(max_length=20, default="NGN")
    populate_on = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "balance_saving_balance"


@receiver(post_save, sender=SavingAccount)
def saving_balance(sender, instance, created, **Kwargs):
    if created:
        BSavingBalance.objects.create(saving=instance, user_id=instance.user_id)


# Current Balance----------------------------------------


class BCurrentBalance(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    balance = models.DecimalField(max_digits=60, decimal_places=4, default=0)
    current = models.OneToOneField(CurrentAccount, on_delete=models.DO_NOTHING)
    currency = models.CharField(max_length=20, default="NGN")
    populate_on = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "balance_current_balance"


@receiver(post_save, sender=CurrentAccount)
def current_balance(sender, instance, created, **Kwargs):
    if created:
        BCurrentBalance.objects.create(current=instance, user_id=instance.user_id)


# LINKED BALANCE-----------------------------------------------------------------------


class BLinkedBalance(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    balance = models.DecimalField(max_digits=60, decimal_places=4, default=0)
    linked = models.OneToOneField(LinkedAccount, on_delete=models.DO_NOTHING)
    currency = models.CharField(max_length=20, default="NGN")
    populate_on = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "balance_linked_balance"


@receiver(post_save, sender=LinkedAccount)
def Linked_balance(sender, instance, created, **Kwargs):
    if created:
        BLinkedBalance.objects.create(linked=instance, user_id=instance.created_by_id)


# WALLET BALANCE ------------------------------------------------------


class BWalletBalance(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    balance = models.DecimalField(max_digits=60, decimal_places=4, default=0)
    wallet = models.OneToOneField(BWallet, on_delete=models.DO_NOTHING)
    currency = models.CharField(max_length=20, default="NGN")
    populate_on = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "balance_bwallet_balance"


@receiver(post_save, sender=BWallet)
def current_balance(sender, instance, created, **Kwargs):
    if created:
        BWalletBalance.objects.create(wallet=instance, user_id=instance.user_id)


# EXTERNAL TRANSACTIONS--------------------------------------------------------------


class ExternalTransactions(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    txn_amount = models.DecimalField(max_digits=60, decimal_places=4)
    txn_status = models.CharField(max_length=20)
    txn_id = models.TextField()
    txn_init = models.DateTimeField(auto_now=True)
    txn_datetime = models.DateTimeField(auto_now=True)
    txn_type = models.CharField(max_length=10)
    txn_via = models.CharField(max_length=110)
    currency = models.CharField(max_length=10, default="NGN")
    Buser = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)
    charges = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    Buuid = models.TextField()
    Euser = JSONField()
    txn_initiate = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.txn_id = f"BTXN-EX-{uuid.uuid4()}"
        super(ExternalTransactions, self).save(*args, **kwargs)

    class Meta:
        db_table = "transaction_external_transaction"


class InternalTransactions(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    txn_amount = models.DecimalField(max_digits=60, decimal_places=4)
    currency = models.CharField(max_length=10, default="NGN")
    txn_status = models.CharField(max_length=20)
    txn_id = models.TextField()
    txn_init = models.DateTimeField(auto_now=True)
    txn_datetime = models.DateTimeField(auto_now=True)
    user_sent = models.ForeignKey(user_basic_info, related_name="amount_sent_by", on_delete=models.DO_NOTHING)
    uuid_sent = models.TextField()
    user_received = models.ForeignKey(user_basic_info, related_name="amount_received_by", on_delete=models.DO_NOTHING)
    uuid_received = models.TextField()
    charges = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    txn_initiate = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.txn_id = f"BTXN-IN-{uuid.uuid4()}"
        super(InternalTransactions, self).save(*args, **kwargs)

    class Meta:
        db_table = "transaction_internal_transaction"


class InterestOnSaving(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    interest = models.FloatField(default=0)

    class Meta:
        db_table = "balance_interest"


class RequestMoney(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    requested_amount = models.DecimalField(max_digits=60, decimal_places=4)
    requested_status = models.CharField(choices=request_status_choices, max_length=4, default=0)
    requested_by_user = models.ForeignKey(user_basic_info, related_name="requested_by", on_delete=models.DO_NOTHING)
    requested_to_user = models.ForeignKey(user_basic_info, related_name="requested_to", on_delete=models.DO_NOTHING)
    requested_datetime = models.DateTimeField(auto_now=True)
    requested_axn_date_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "transaction_requested_money"


class MyQRcode(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    qrcode = models.ImageField(upload_to="qrcode")
    qrcodeuuid = models.TextField(blank=True, null=True, unique=True)
    qr_datetime = models.DateTimeField(auto_now=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "transaction_qrcode"

    def save(self, *args, **kwargs):
        qr_data = {}
        user_info = user_basic_info.objects.get(id=self.user_id)
        global avatar_url
        try:
            user_avatar_ = user_avatar.objects.get(user_id=self.user_id)
            if user_avatar_.updated == "avatar_image":

                avatar_url = f"http://192.168.29.44:3000/media/{user_avatar_.avatar_image}"
            elif user_avatar_.updated == "avatar_default":
                default_avatar_id = user_avatar_.avatar_id
                avatar_image = DefaultAvatar.objects.get(id=default_avatar_id).avatar
                avatar_url = f"http://192.168.29.44:3000/media/{avatar_image}"
        except:
            avatar_url = ""
        qr_data["user_name"] = f"{user_info.first_name} {user_info.last_name}"
        qr_data["contact_no"] = user_info.mob_no
        qr_data["avatar_url"] = avatar_url
        qr_data_byte = json.dumps(qr_data).encode("ascii")
        base64_byte = base64.b64encode(qr_data_byte)
        base64_str = base64_byte.decode("ascii")
        self.qrcodeuuid = base64_str
        my_qrcode = qrcode.make(self.qrcodeuuid)
        canvas = Image.new("RGB", (650, 650), 'white')
        # draw = ImageDraw.Draw(canvas)
        canvas.paste(my_qrcode)
        fname = f'qr_code-{self.user_id}.png'
        buffer = BytesIO()
        canvas.save(buffer, 'PNG')
        self.qrcode.save(fname, File(buffer), save=False)
        canvas.close()
        super().save(*args, **kwargs)


# class userCharges(models.Model):
#     objects = None
#     id = models.AutoField(primary_key=True)
#     charged_for = models.TextField(null=True, blank=True)
#     charged_amount = models.DecimalField(max_digits=10, decimal_places=4, default=0)
#     charged_date = models.DateTimeField(auto_now=True)
#     charge_status = models.BooleanField(default=False)
#     user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

#     class Meta:
#         db_table = "transaction_charges"


class UserBankRelation(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    account_detail = models.JSONField()
    bank_code = models.TextField(null=True, blank=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_bank_transfer_link"

class Internal_Charges(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    charged_amount = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    charged_for = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    acc_uuid =  models.TextField(blank=True, null=True, unique=True)
    in_charged_date = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "internal_charges"


class External_Charges(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    external_charge = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    charged_amount = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    charged_for = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    acc_uuid =  models.TextField(blank=True, null=True, unique=True)
    ex_charged_date = models.DateTimeField(auto_now=True)
    ex_charge_status = models.BooleanField(default=False)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "external_charges"
