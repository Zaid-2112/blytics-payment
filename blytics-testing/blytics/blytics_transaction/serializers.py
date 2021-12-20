from rest_framework import serializers
from .models import *
from udf.udf import *
from blytics_user.models import user_phone_detail
from django.contrib.auth.hashers import make_password


class RequestMoneySerializer(serializers.ModelSerializer):

    class Meta:
        model = RequestMoney
        fields = ("requested_amount", "requested_status")


