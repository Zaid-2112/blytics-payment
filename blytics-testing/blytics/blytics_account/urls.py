from django.urls import path
from .views import *


urlpatterns = [
    path("create-saving-account", create_saving_account),
    path("start-tracker", savings_tracker_view),
    path("get-tracker", get_user_tracker),
    path("get-accounts", get_accounts),
    path("get-particular-account", get_particular_account),
    path('config-account', config_account),
    path('create-current-account', current_account),
    path('create-linked-account', linked_account),
    path('check-tpin', pin_validation),
    path('change-tpin', change_tpin),
    path('wallet-tpin', wallet_tpin),
    path('change-wallet-tpin', change_wallet_tpin),
]

handler404 = "blytics_user.views.data_not_found"
