from rest_framework import serializers
from .models import *
from udf.udf import *
from django.contrib.auth.hashers import make_password

try:
    question = SecurityQuestion.objects.all()
    question = [(question.id, question.question) for question in question]
except:
    question = []


class user_phone_serializer(serializers.ModelSerializer):

    country_code = serializers.CharField(required=False)

    class Meta:
        model = user_phone_detail
        fields = ('mob_no', 'mob_verified', 'device_token','device_data','country_code')

    def update(self, instance, validated_data):
        device_data = instance.device_data
        instance.mob_no = validated_data.get('mob_no', instance.mob_no)
        instance.mob_verified = validated_data.get('mob_verified', instance.mob_verified)
        instance.device_token = validated_data.get('device_token', instance.device_token)
        instance.device_data = validated_data.get('device_data', instance.device_data)
        instance.country_code = validated_data.get('country_code', instance.country_code)
        instance.save()
        if type(instance.device_data).__name__ != 'NoneType' and device_data != instance.device_data :
            DeviceData.objects.create(version=instance.device_data['version'], api_level=instance.device_data['api_level'], device_id=instance.device_data['device_id'], fingerprint=instance.device_data['fingerprint'], device_model=instance.device_data['device_model'], user_id=instance.user_id)
        user_basic_info.objects.filter(id=instance.user_id).update(mob_no=instance.mob_no)
        return instance


class user_basic_serializer(serializers.ModelSerializer):

    state = serializers.CharField(required=False)
    country = serializers.CharField(required=False)
    user_phone = user_phone_serializer(many=False)

    class Meta:
        model = user_basic_info
        fields = ('first_name', 'last_name', 'dob', 'email', 'gender', 'address', 'password',
                  'user_phone', 'pin_code', 'state', 'country')

    def create(self, validated_data):
        mob_data = validated_data.pop('user_phone')
        password = make_password(validated_data.pop('password'))
        is_local = True
        if mob_data['country_code'] != "+234" and mob_data['country_code'] != "+91":
            is_local = False
        user_reg = user_basic_info.objects.create(password=password, is_local=is_local, mob_no=mob_data['mob_no'], **validated_data)
        user_phone = user_phone_detail.objects.create(user=user_reg, **mob_data)
        user_device = user_phone.device_data
        if type(user_device).__name__ != 'NoneType':
            DeviceData.objects.create(version=user_device['version'], api_level=user_device['api_level'], device_id=user_device['device_id'], fingerprint=user_device['fingerprint'], device_model=user_device['device_model'], user=user_reg)
        PasswordData.objects.create(password=user_reg.password, user=user_reg)
        return user_reg


class user_detail_update(serializers.ModelSerializer):
    class Meta:
        model = user_basic_info
        fields = ('first_name', 'last_name', 'dob', 'gender', 'email', 'address', 'pin_code', 'state', 'country', 'email_verified')

    def update(self, instance, validated_data):

        first_name = instance.first_name
        last_name = instance.last_name
        gender = instance.gender
        dob = instance.dob
        instance.first_name = validated_data.get("first_name", instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.dob = validated_data.get('dob', instance.dob)
        instance.gender = validated_data.get('gender', instance.gender)
        instance.email = validated_data.get('email', instance.email)
        instance.email_verified = validated_data.get('email_verified', instance.email_verified)
        instance.address = validated_data.get('address', instance.address)
        instance.pin_code = validated_data.get('pin_code', instance.pin_code)
        instance.country = validated_data.get('country', instance.country)
        instance.state = validated_data.get('state', instance.state)
        instance.save()

        if first_name != instance.first_name or last_name != instance.last_name or gender != instance.gender or dob != instance.dob:
           user_verification.objects.filter(user_id=instance.id).update(bvn_verified=False, doc_verified=False)
        return instance


class LinkedUserSerializer(serializers.ModelSerializer):
    user_phone = user_phone_serializer(many=False, required=False)

    class Meta:
        model = user_basic_info
        fields = ('first_name', 'last_name', 'email', 'address',
                  'user_phone', "country", "state", "pin_code")


    def create(self, validated_data):
        mob_data = ""
        is_local = True
        mob_no = 0
        mob_data_avail = False

        if validated_data.get('user_phone') != None :
            mob_data = validated_data.pop("user_phone")
            if mob_data['country_code'] != "+234" and mob_data['country_code'] != "+91":
                is_local = False
                mob_no = mob_data['mob_no']
                mob_data_avail = True
        email = validated_data.get("email")
        if email == "" or email == None:
            validated_data.pop("email")
        user_reg = user_basic_info.objects.create(is_primary=False, is_local=is_local, mob_no=mob_no, **validated_data)
        if mob_data_avail:
            user_phone_detail.objects.create(user=user_reg, **mob_data)
        return user_reg


class LinkedUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = user_basic_info
        fields = ('first_name', 'last_name', 'dob', 'email', 'address', 'is_primary')

    def update(self, instance, validated_data):
        instance.first_name = validated_data.get("first_name", instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.dob = validated_data.get('dob', instance.dob)
        instance.email = validated_data.get('email', instance.email)
        instance.is_primary = validated_data.get('is_primary', instance.is_primary)
        instance.save()

        return instance


class UserSQSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserSecurityQuestion
        fields = ('que_data',)

    def create(self, validated_data):
        usersq = UserSecurityQuestion.objects.create(**validated_data)
        usersq.que_data = sorted(usersq.que_data, key=lambda i: i["ques_no"])
        usersq.save()
        return usersq

    def update(self, instance, validated_data):
        i = 0
        if len(instance.que_data) > 1:
            for que_data in validated_data["que_data"]:
                index = int(f"{int(que_data['ques_no']) - 1}")
                instance.que_data[index] = validated_data.get('que_data', instance.que_data[index])[i]
                i += 1
        else:
            if int(instance.que_data[0]["ques_no"]) == int(validated_data["que_data"][0]["ques_no"]):
                instance.que_data = validated_data.get('que_data', instance.que_data)
            else:
                instance.que_data.extend(validated_data.get('que_data'))
        instance.que_data = sorted(instance.que_data, key=lambda i: i["ques_no"] )
        instance.save()
        return instance
