from dateutil.utils import today
from rest_framework import serializers
from .models import *
from udf.udf import *


class SavingAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavingAccount
        fields = ("acc_purpose", "is_default", 'withdraw_date', 'tpin')

    def create(self, validated_data):

        last_ = SavingAccount.objects.last()
        if last_:
            acc_no = last_.acc_no + 1
            acc_uuid = 'BSAV-' + str(uuid.uuid4())
        else:
            acc_no = int(account_basic[0]) + 1
            acc_uuid = 'BSAV-' + str(uuid.uuid4())
        validated_data['tpin'] = make_password(str(validated_data['tpin']))
        primary_account = SavingAccount.objects.create(acc_no=acc_no, acc_uuid=acc_uuid, **validated_data)
        return primary_account


class UpdateSavingAccount(serializers.ModelSerializer):
    class Meta:
        model = SavingAccount
        fields = ('acc_uuid', 'is_default')

    def update(self, instance, validated_data):
        instance.is_default = validated_data.get('is_default', instance.is_default)
        SavingAccount.objects.filter(user_id=instance.user_id).update(is_default=False)
        instance.save()
        return instance


class ConfigSavingAccountSerializer(serializers.ModelSerializer):

    class Meta:
        model = SavingAccountConfigure
        fields = ('is_active', 'is_expire')

    def update(self, instance, validated_data):
        pre_instance_active = instance.is_active
        pre_instance_expire = instance.is_expire
        instance.is_active = validated_data.get('is_active', instance.is_active)
        instance.is_expire = validated_data.get('is_expire', instance.is_expire)
        if pre_instance_active == False and instance.is_active == True:
            instance.reactivate_at = datetime.now()
        elif pre_instance_active == True and instance.is_active == False:
            instance.deactivate_at = datetime.now()
        if pre_instance_expire == False and instance.is_expire == True:
            instance.expire_at = datetime.now()
            instance.is_active = False
            instance.deactivate_at = datetime.now()

        instance.save()
        return instance


class SavingTrackerSerializer(serializers.ModelSerializer):

    class Meta:
        model = SavingTracker
        fields = ('start_date', 'complete_date', 'targeted_amount', 'saving_basis')

        def create(self, validated_data):
            saving_tracker = SavingTracker.objects.create(**validated_data)
            return saving_tracker


# Todo check balance api if user deactivate acc


class CurrentAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurrentAccount
        fields = ('is_default', 'tpin')

    def create(self, validated_data):

        last_ = CurrentAccount.objects.last()
        if last_:
            acc_no = last_.acc_no + 1
            acc_uuid = 'BCUR-' + str(uuid.uuid4())
        else:
            acc_no = int(account_basic[1]) + 1
            acc_uuid = 'BCUR-' + str(uuid.uuid4())
        validated_data['tpin'] = make_password(str(validated_data['tpin']))
        primary_account = CurrentAccount.objects.create(acc_no=acc_no, acc_uuid=acc_uuid, **validated_data)

        return primary_account


class ConfigCurrentAccountSerializer(serializers.ModelSerializer):

    class Meta:
        model = CurrentAccountConfigure
        fields = ('is_active', 'is_expire', 'round_up_saving')

    def update(self, instance, validated_data):
        pre_instance_active = instance.is_active
        pre_instance_expire = instance.is_expire
        instance.is_active = validated_data.get('is_active', instance.is_active)
        instance.is_expire = validated_data.get('is_expire', instance.is_expire)
        instance.round_up_saving = validated_data.get("round_up_saving",instance.round_up_saving)
        if pre_instance_active == False and instance.is_active == True:
            instance.reactivate_at = datetime.now()
        elif pre_instance_active == True and instance.is_active == False:
            instance.deactivate_at = datetime.now()
        if pre_instance_expire == False and instance.is_expire == True:
            instance.expire_at = datetime.now()
            instance.is_active = instance.round_up_saving = False
            instance.deactivate_at = datetime.now()
            CurrentAccount.objects.filter(id=instance.current_id).update(is_default=False)


        instance.save()
        return instance


class LinkedAccountConfigSerializer(serializers.ModelSerializer):

    class Meta:
        model = LinkedAccountConfigure
        fields = ('accessible_days', 'withdrawal_limit')


class LinkedAccountSerializer(serializers.ModelSerializer):

    config_link_account = LinkedAccountConfigSerializer(many=False)

    class Meta:
        model = LinkedAccount
        fields = ('tpin', 'config_link_account')

    def create(self, validated_data):
        config_link = validated_data.pop('config_link_account')
        last_ = LinkedAccount.objects.last()
        if last_:
            acc_no = last_.acc_no + 1
            acc_uuid = "BLIN-" + str(uuid.uuid4())
        else:
            acc_no = int(account_basic[2]) + 1
            acc_uuid = "BLIN-" + str(uuid.uuid4())

        validated_data['tpin'] = make_password(validated_data['tpin'])
        linked_account = LinkedAccount.objects.create(acc_no = acc_no, acc_uuid=acc_uuid,**validated_data)
        LinkedAccountConfigure.objects.create(linked_id=linked_account.id,**config_link)
        return linked_account


class ConfigLinkedAccountSerializer(serializers.ModelSerializer):

    class Meta:
        model = LinkedAccountConfigure
        fields = ('is_active', 'is_expire', 'accessible_days')

    def update(self, instance, validated_data):
        pre_instance_active = instance.is_active
        pre_instance_expire = instance.is_expire
        instance.is_active = validated_data.get('is_active', instance.is_active)
        instance.is_expire = validated_data.get('is_expire', instance.is_expire)
        instance.accessible_days = validated_data.get('accessible_days', instance.accessible_days)
        if pre_instance_active == False and instance.is_active == True:
            instance.reactivate_at = datetime.now()
        elif pre_instance_active == True and instance.is_active == False:
            instance.deactivate_at = datetime.now()
        if pre_instance_expire == False and instance.is_expire == True:
            instance.expire_at = datetime.now()
            instance.is_active = instance.round_up_saving = False
            instance.deactivate_at = datetime.now()

        instance.save()
        return instance








