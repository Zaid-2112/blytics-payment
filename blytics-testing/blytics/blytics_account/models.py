import uuid
from datetime import datetime
from blytics_user.models import user_basic_info, RelatedLinkedPrimary
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from udf.fund_calculation import *
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import JSONField


# Create your models here.

account_basic = get_basic_account()


# SAVING ACCOUNT---------------------------------------------


class SavingAccount(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    acc_uuid = models.TextField(unique=True, editable=False)
    acc_no = models.PositiveBigIntegerField(null=True, blank=True, unique=True, editable=False)
    acc_purpose = models.CharField(max_length=100, blank=False, null=False, default='Saving')
    is_default = models.BooleanField(default=False)
    withdraw_date = models.DateField(null=True, blank=True)
    tpin = models.TextField()
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    def __int__(self):
        return self.acc_no

    class Meta:
        db_table = "account_saving_accounts"


class SavingAccountConfigure(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(default=datetime.now)
    is_active = models.BooleanField(default=True)
    is_expire = models.BooleanField(default=False)
    reactivate_at = models.DateTimeField(null=True, blank=True)
    deactivate_at = models.DateTimeField(null=True, blank=True)
    expire_at = models.DateTimeField(null=True, blank=True)
    saving = models.OneToOneField(SavingAccount, on_delete=models.DO_NOTHING)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING, default=0)

    class Meta:
        db_table = "account_saving_configuration"


@receiver(post_save, sender=SavingAccount)
def saving_account_configure(sender, instance, created, **kwargs):
    if created:
        SavingAccountConfigure.objects.create(deactivate_at=instance.withdraw_date, saving=instance,
                                              user_id=instance.user_id)


class SavingTracker(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    start_date = models.DateField(default=datetime.now)
    complete_date = models.DateField(null=True, blank=True)
    targeted_amount = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    target_achieved = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    saving_basis = models.CharField(choices=account_basic[4], max_length=1, default=0)
    saving_acc = models.OneToOneField(SavingAccount, on_delete=models.DO_NOTHING)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = 'account_saving_tracker'


class TrackerInfo(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    daily_basis = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    weekly_basis = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    monthly_basis = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    goal_achieved = models.FloatField(default=0)
    saving_tracker = models.OneToOneField(SavingTracker, on_delete=models.DO_NOTHING)
    saving_acc = models.OneToOneField(SavingAccount, on_delete=models.DO_NOTHING)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = 'account_tracker_info'


@receiver(post_save, sender=SavingTracker)
def tracker_info(sender, instance, created, **Kwargs):
    if created:
        targeted_amount = grail(instance)
        TrackerInfo.objects.create(daily_basis=targeted_amount[0], weekly_basis=targeted_amount[1],
                                   monthly_basis=targeted_amount[2], goal_achieved=targeted_amount[3],
                                   saving_tracker=instance, user=instance.user, saving_acc=instance.saving_acc)


# CURRENT ACCOUNT-----------------------------------------------------------


class CurrentAccount(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    acc_uuid = models.TextField(unique=True, editable=False)
    acc_no = models.PositiveBigIntegerField(unique=True, editable=False)
    is_default = models.BooleanField(default=False)
    tpin = models.TextField()
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_current_accounts"


class CurrentAccountConfigure(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(default=datetime.now)
    round_up_saving = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_expire = models.BooleanField(default=False)
    reactivate_at = models.DateTimeField(null=True, blank=True)
    deactivate_at = models.DateTimeField(null=True, blank=True)
    expire_at = models.DateTimeField(null=True, blank=True)
    current = models.OneToOneField(CurrentAccount, on_delete=models.DO_NOTHING)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_current_configuration"


@receiver(post_save, sender=CurrentAccount)
def current_account_configure(sender, instance, created, **kwargs):
    if created:
        CurrentAccountConfigure.objects.create(current=instance, user=instance.user)


# LINKED ACCOUNT------------------------------------------------------------------------------------


class LinkedAccount(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    acc_uuid = models.TextField(unique=True, editable=False)
    acc_no = models.PositiveBigIntegerField(editable=False, unique=True)
    tpin = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey(user_basic_info, related_name="%(class)s_is_primary", on_delete=models.DO_NOTHING)
    created_for = models.ForeignKey(user_basic_info, related_name="%(class)s_is_secondary", on_delete=models.DO_NOTHING)
    related = models.OneToOneField(RelatedLinkedPrimary, on_delete = models.DO_NOTHING)
    class Meta:
        db_table = "account_linked_accounts"


class LinkedAccountConfigure(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(default=datetime.now())
    is_active = models.BooleanField(default=True)
    is_expire = models.BooleanField(default=False)
    reactivate_at = models.DateTimeField(null=True, blank=True)
    deactivate_at = models.DateTimeField(null=True, blank=True)
    accessible_days = JSONField(default=['all'])
    withdrawal_limit = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    linked = models.OneToOneField(LinkedAccount, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_linked_configuration"


@receiver(post_save, sender=RelatedLinkedPrimary)
def linkedaccount(sender, instance, created, **kwargs):
    if created:
        last_ = LinkedAccount.objects.all().last()
        if last_:
            acc_no = last_.acc_no +1
        else:
            acc_no = int(account_basic[2] + 1)
        uuid_ = uuid.uuid4()
        LinkedAccount.objects.create(created_by_id=instance.primary_id,
                                     created_for_id=instance.secondary_id, acc_uuid=uuid_, acc_no=acc_no, related=instance)

@receiver(post_save, sender=LinkedAccount)
def linkedaccounconfig(sender, instance, created, **kwargs):
    if created:
        LinkedAccountConfigure.objects.create(linked=instance)


# BLYTICS WALLET ----------------------------------------------------------------------------


class BWallet(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    wallet_uuid = models.TextField(editable=False, unique=True)
    wallet_id = models.BigIntegerField(editable=False, unique=True)
    tpin = models.TextField(null=True, blank=True, default="none")
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_blytics_wallet"


class BWalletConfigure(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    is_active = models.BooleanField(default=True)
    is_expired = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=datetime.now)
    reactivate_at = models.DateTimeField(null=True, blank=True)
    deactivate_at = models.DateTimeField(null=True, blank=True)
    expire_at = models.DateTimeField(null=True, blank=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)
    wallet = models.OneToOneField(BWallet, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "account_wallet_configurations"


def create_b_wallet(user_id):
        last_ = BWallet.objects.last()
        if last_ is not None or "":
            wallet_id = last_.wallet_id + 1
            wallet_uuid = "BWAL-" + str(uuid.uuid4())
        else:
            wallet_id = int(account_basic[5]) + 1
            wallet_uuid = "BWAL-" + str(uuid.uuid4())
        BWallet.objects.create(user_id=user_id, wallet_uuid=wallet_uuid, wallet_id=wallet_id)


@receiver(post_save, sender=BWallet)
def b_wallet_configure(sender, instance, created, **kwargs):
    if created:
        BWalletConfigure.objects.create(wallet=instance, user=instance.user)


class LinkedAccountLimit(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    max_limit = models.PositiveIntegerField(default=2)
    limit_reached = models.PositiveIntegerField(default=0)
    primary_user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)
    populate_on = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'account_linked_account_limit '


# @receiver(post_save, sender=CurrentAccount)
# def set_default_limit(sender, instance, created, **kw):
#     if created:
#         LinkedAccountLimit.objects.create(primary_user_id=instance.user_id, current_account_id=instance.id)



