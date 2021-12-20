from django.urls import path
from .views import *
from .bvn import *

urlpatterns = [

    path("sign_up/", signup_user),
    path("update_user/", signup_user),
    path("linked-user", linked_user),
    path("get-user-profile", get_user_profile),
    # path("update-user-info/",update_user),
    # path("update-user-info/",update_user),
    path("send-otp", generate_otp),
    path("notify_me_on", user_notify),
    path("verify_user", verify_user),
    path("log-in/", user_login),
    path("log-out/", user_logout),
    path("check_exist/", check_exist),
    path("change_password/", password_update),
    path("check-update-password/", check_update_password),
    path("bvn_verify/", bvn_check),
    path("check_doc/", check_doc_stub),
    path("change-mob-no", update_mob_no),
    path("update-bvn/", update_bvn),
    path("register-bvn", register_bvn),
    path("user-avatar", avatar_view),
    path("get-user-avatar", get_user_avatar),
    path("update-avatar/", update_avatar),
    path("update-device/", update_device),
    path("loginwithotp", login_with_otp),
    path("avatar-image", add_avatar),
    path("user-security-question", user_security_question),
    path("get-user-security-question", get_user_security_ques),
    # path("get_bvn", get_bvn),
    path("delete_user", delete_user), # Todo remove before final submission
    path("security-question", security_question),  # Todo add to admin panel
    path("check-pin-sq", check_sq_pin),
    path("notification", notification_view),
]

handler404 = "blytics_user.views.data_not_found"

