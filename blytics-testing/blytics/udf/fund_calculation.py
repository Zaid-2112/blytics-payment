from datetime import date
from django.conf import settings


def get_basic_account():
    saving_prefix = getattr(settings, 'SAVING_ACCOUNT_NUMBER')
    current_prefix = getattr(settings, 'CURRENT_ACCOUNT_NUMBER')
    linked_prefix = getattr(settings, 'LINKED_ACCOUNT_NUMBER')
    max_withdraw = getattr(settings, 'MAX_WITHDRAWAL_LIMIT')
    save_on = getattr(settings, 'SAVING_BASIS')
    wallet_prefix = getattr(settings,'WALLET_ACCOUNT_NUMBER')
    return saving_prefix, current_prefix, linked_prefix, max_withdraw, save_on, wallet_prefix


def grail(unit):
    targeted_amt = float(unit.targeted_amount)
    days_in_total = (unit.complete_date - unit.start_date).days
    goal_achieved = unit.target_achieved/unit.targeted_amount
    target_per_day = targeted_amt/days_in_total
    return target_per_day, target_per_day * 7, target_per_day * 30, goal_achieved
