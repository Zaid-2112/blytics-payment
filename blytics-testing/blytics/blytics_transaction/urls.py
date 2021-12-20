from django.urls import path
from .views import *
from .flutterwave import *


urlpatterns = [
            path('init_transaction', init_transaction),
            path('check_t_pin', check_t_pin),
            path('internal-transaction', internal_transaction),
            path('total-amount', identify_transaction),
            path('receive-txn-via-bank', receive_txn_via_bank),
            path("txn-filter", txn_filter),
            path("schedule-payment", schedule_payment),
            path("pdf-transaction", transaction_pdf),
            path("request-money", request_money),
            path("qrcode", my_qrcode),
            path("send_money_bank", send_money_bank),
            path("authenticate_bank_account", authenticate_bank_account),
            path("add-bank", add_bank),
            path("balance", fetch_account_balance),
            path("self-transfer", self_transaction),
            path("link-account-service", link_account_service),
            path("internal-charges", fetch_internal_charges),
            path("exxternal-charges", fetch_external_charges)
]

handler404 = "blytics_user.views.data_not_found"
