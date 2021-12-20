from datetime import datetime
from django.conf import settings
from django.db import models
from django.db.models import JSONField
from django.db.models.signals import post_save
from django.dispatch import receiver
import secrets
from django.contrib.sites.shortcuts import get_current_site
from requests import request


gender = settings.GENDER


class DefaultAvatar(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    avatar = models.ImageField(upload_to="image/Avatar")

    class Meta:
        db_table = "avatar"


class user_basic_info(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=200, blank=True)
    last_name = models.CharField(max_length=200, blank=True)
    dob = models.DateField(blank=True, null=True)
    gender = models.CharField(choices=gender, max_length=1, blank=True, null=True)
    email = models.EmailField(max_length=200, blank=True, null=True, unique=True)
    email_verified = models.BooleanField(default=False)
    mob_no = models.PositiveBigIntegerField(blank=True, null=True)
    address = models.TextField(null=True, blank=True)
    state = models.TextField(null=True, blank=True)
    country = models.TextField(default='Nigeria', null=True, blank=True)
    pin_code = models.TextField(null=True, blank=True)
    password = models.TextField(null=True, blank=True)
    is_primary = models.BooleanField(default=True)
    is_local = models.BooleanField(default=False)

    def __str__(self):
        return self.first_name

    class Meta:
        db_table = 'user_info_KYC'


class user_phone_detail(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    country_code = models.CharField(max_length=10, default="+234", null=True, blank=True)
    mob_no = models.PositiveBigIntegerField(unique=True)
    device_token = models.TextField(null=True, blank=True)
    device_data = JSONField(null=True, blank=True)
    mob_verified = models.BooleanField(default=False)
    con_mob = models.TextField(null=True, blank=True)
    populate_on = models.DateTimeField(auto_now=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.CASCADE)

    def save(self, *args, **kwargs):
        self.populate_on = datetime.now()
        self.con_mob = f"{self.country_code}{self.mob_no}"
        return super(user_phone_detail, self).save(*args, **kwargs)

    def __int__(self):
        return self.mob_no

    class Meta:
        db_table = 'user_contact'


class user_verification(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    bvn_number = models.BigIntegerField(unique=True, null=True, blank=True)
    identity_proof_document = models.FileField(blank=True, null=True, upload_to='file/user_doc')
    address_proof_document = models.FileField(blank=True, null=True, upload_to="file/user_doc")
    user_image = models.ImageField(blank=True, null=True, upload_to="image/user_image")
    identity_proof = models.TextField(null=True, blank=True)
    address_proof = models.TextField(null=True, blank=True)
    bvn_verified = models.BooleanField(default=False)
    doc_verified = models.BooleanField(default=False)
    populate_on = models.DateTimeField(auto_now=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.CASCADE)

    class Meta:
        db_table = 'user_verification_KYC'

    def save(self, *args, **kwargs):
        self.populate_on = datetime.now()
        return super(user_verification, self).save(*args, **kwargs)


class user_access_detail(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(null=True, blank=True)
    last_login = models.DateTimeField(null=True, blank=True)
    last_logout = models.DateTimeField(null=True, blank=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.CASCADE)

    class Meta:
        db_table = 'user_access_detail'


class login_logout_info(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    login_time = models.DateTimeField(null=True, blank=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "user_login_logout_info"


class user_session_token(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    token = models.TextField(blank=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "user_token"


class user_avatar(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    avatar_id = models.IntegerField(null=True, blank=True, default=0)
    avatar_image = models.ImageField(null=True, blank=True, upload_to="image/user_avatar")
    updated = models.CharField(max_length=15, blank=True, null=True)
    user = models.OneToOneField(user_basic_info, on_delete=models.CASCADE)
    populate_on = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_avatar"

    def save(self, *args, **kwargs):
        self.populate_on = datetime.now()
        return super(user_avatar, self).save(*args, **kwargs)


@receiver(post_save, sender=user_basic_info)
def user_accessed(sender, instance, created, **K):
    created_at = datetime.now()

    if created:
        user_access_detail.objects.create(user=instance, created_at=created_at)
        instance.user_access_detail.save()


class UserBlock(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    login_try = models.SmallIntegerField()
    is_block = models.BooleanField(default=False)
    block_time = models.DateTimeField(null=True, blank=False)
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = 'user_block'


class RelatedLinkedPrimary(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    relation = models.TextField(null=True, blank=True)
    delivery_address = models.TextField(null=True, blank=True)
    buser = models.BooleanField(default=False)
    primary = models.ForeignKey(user_basic_info, related_name='primary', on_delete=models.DO_NOTHING)
    secondary = models.ForeignKey(user_basic_info, related_name="secondary", on_delete=models.DO_NOTHING)
    populate_on = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_primary_linked_relation'

    def save(self, *args, **kwargs):
        self.populate_on = datetime.now()
        return super(RelatedLinkedPrimary, self).save(*args, **kwargs)


class SecurityQuestion(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    question = models.TextField()

    class Meta:
        db_table = 'security_questions'


class UserSecurityQuestion(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    que_data = JSONField()
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)
    populate_on = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_security_question'

    def save(self, *args, **kwargs):
        self.populate_on = datetime.now()
        return super(UserSecurityQuestion, self).save(*args, **kwargs)


class DeviceData(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    version = models.TextField()
    api_level = models.TextField()
    device_id = models.TextField()
    fingerprint = models.TextField()
    device_model = models.TextField()
    date_device_added = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = 'user_device_data'


class PasswordData(models.Model):
    objects = None
    id = models.AutoField(primary_key=True)
    password = models.TextField()
    password_added = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = 'user_password_detail'

    def save(self, *args, **kwargs):
        self.password_added = datetime.now()
        return super(PasswordData, self).save(*args, **kwargs)


class UserNotificationChoice(models.Model):

    objects = None
    id = models.AutoField(primary_key=True)
    notification_on = models.JSONField(default=["SMS", ])
    user = models.OneToOneField(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "user_notification_choice"


@receiver(post_save, sender = user_basic_info)
def user_notify(sender, instance, created, **k):
    if created:
        UserNotificationChoice.objects.create(user=instance)


class UserNotification(models.Model):

    objects = None
    id = models.AutoField(primary_key=True)
    title = models.TextField(null=True, blank=True)
    message = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=10, null=True, blank=True)
    notification_date = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(user_basic_info, on_delete=models.DO_NOTHING)

    class Meta:
        db_table = "user_notification"

