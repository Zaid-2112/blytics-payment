from django.contrib import admin
from .models import *

# Register your models here.


class user_basic_info_admin(admin.ModelAdmin):

    readonly_fields = ('first_name', 'last_name',
                       'dob',  'email','mob_no','gender','address','state','country',
                       'pin_code')
    empty_value_display = 'empty'
    exclude = ('password',)
    # list_editable = False


admin.site.register(user_basic_info,user_basic_info_admin)
