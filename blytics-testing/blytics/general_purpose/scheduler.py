from apscheduler.schedulers.background import BackgroundScheduler
from datetime import timedelta, datetime
from blytics_account.models import *
from udf.udf import datetime_difference
import time
from django.core.mail import send_mail
from django.conf import settings
from blytics_user.models import PasswordData, user_basic_info, user_phone_detail
from general_purpose.scheduler import *


def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(account_reactivate_notification, 'cron', hour=00)
    scheduler.add_job(password_change_notification, 'cron', hour=00)
    scheduler.add_job(account_maturity_notification, 'cron', hour=00)
    scheduler.start()


week_day = datetime.today().weekday()


def account_reactivate_notification():
    configure_detail = [SavingAccountConfigure.objects.filter(is_active=False, is_expire=False), CurrentAccountConfigure.objects.filter(is_active=False, is_expire=False)]
    for deactivated_check in configure_detail:
        for deactivated in deactivated_check:
            days_passed = datetime_difference(deactivated.deactivate_at.date(),datetime.today().date())
            if days_passed.days <= 7 and (week_day == 0 or week_day == 2 or week_day == 4):
                user_info = user_basic_info.objects.get(id=deactivated.user_id)
                user_email = user_info.email
                phone_detail = user_phone_detail.objects.get(user_id=user_info.user_id)

                modal_name = type(deactivated).__name__
                if modal_name == "SavingAccountConfigure":
                    account_type = "Saving"
                    acc_no = SavingAccount.objects.get(id=deactivated.saving_id).acc_no
                elif modal_name == "CurrentAccountConfigure":
                    account_type = 'Current'
                    acc_no = CurrentAccount.objects.get(id = deactivated.current_id).acc_no
                try:
                    notify_on = UserNotificationChoice.objects.get(user_id=user_info.user_id).notification_on
                except:
                    notify_on = ["SMS"]
                if "Email" in notify_on:
                    send_mail('Activate acc', f'Your {account_type} account with account No. :{acc_no} is deactivated. Kindly activate it to continue', settings.EMAIL_HOST_USER, (user_email,))
                data = {}
                data["title"] = "Password Change"
                data["message"] = f"""{user_info.first_name} {user_info.last_name} change your password for 
                                            security and safety purpose"""
                data["token"] = phone_detail.device_token
                send_notification(data)


def password_change_notification():
    notification_date = datetime.today() - timedelta(days=195)
    date_upto_notification = datetime.today() - timedelta(days=180)
    password_notification_detail = PasswordData.objects.filter(password_populate__gte=notification_date, password_populate__lte=date_upto_notification)
    for password_notify in password_notification_detail:
        user_id = password_notify.user_id
        password_populate_on = PasswordData.objects.filter(user_id=user_id).latest('password_populate').password_populate.date()
        if (password_populate_on - notification_date.date()).days < 195 or (password_populate_on - notification_date.date()).days > 180:
            user_info = user_basic_info.objects.filter(id=user_id)[0]
            phone_detail = user_phone_detail.objects.get(user_id=user_id)
            try:
                notify_on = UserNotificationChoice.objects.get(user_id= user_id).notification_on
            except:
                notify_on = ["SMS"]
            data = {}
            data["title"] = "Password Change"
            data["message"] = f"""{user_info.first_name} {user_info.last_name} change your password for 
                            security and safety purpose"""
            data["token"] = phone_detail.device_token
            send_notification(data)
            if "Email" in notify_on:
                user_email = user_info.email
                send_mail('Update password',
                          f"Hey...!!! {user_info.firstname} {user_info.last_name} your password is going to expire in few days. Kindly change the password else you won't able to login ",
                          settings.EMAIL_HOST_USER, (user_email,))


def account_maturity_notification():
    today_ = datetime.today()
    days_upto = today_ + timedelta(days=15)
    saving_account_data = SavingAccount.objects.filter(withdraw_date__gt=datetime.today(), withdraw_date__lt=days_upto)
    for savings_data in saving_account_data:
        user_id = savings_data.user_id
        days_remain = datetime_difference(today_, savings_data.withdraw_date).days
        if days_remain < 0:
            days_remain += 15
        saving_configure_data = SavingAccountConfigure.objects.get(saving_id=savings_data.id, user_id=user_id)
        if saving_configure_data.is_active != False and saving_configure_data.is_expire != True:
            phone_detail = user_phone_detail.objects.get(user_id=user_id)
            user_info = user_basic_info.objects.get(id=user_id)
            try:
                notify_on = UserNotificationChoice.objects.get(user_id=user_id).notification_on
            except:
                notify_on = ["SMS"]
            data = {}
            data["title"] = "Account Maturity"
            data["message"] = f"""Saving Account with account no. 
                {savings_data.acc_no} is going to mature in {days_remain} days."""
            data["token"] = phone_detail.device_token
            send_notification(data)
            if "Email" in notify_on:
                send_mail('Update password',
                          f"Hey...!!! {user_info.firstname} {user_info.last_name} your password is going to expire in few days. Kindly change the password else you won't able to login ",
                          settings.EMAIL_HOST_USER, (user_info.email,))


