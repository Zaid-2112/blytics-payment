from celery import shared_task
from udf.udf import *
from django.core.cache import cache
import time


# @shared_task
# def sign_up_task():
