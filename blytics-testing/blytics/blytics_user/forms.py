from django import forms
from .models import *
try:
    Avatar = DefaultAvatar.objects.all()

    Avatar = [(Avatar.id,f"{Avatar.avatar}") for Avatar in Avatar]
    Avatar.extend(((0,'No Select'),))
    Avatar = sorted(Avatar)
except:
    Avatar = [(0,"No Select")]


class user_bvn_form(forms.ModelForm):
    class Meta:
        model = user_verification
        fields = ("bvn_number", "identity_proof", "address_proof", 'identity_proof_document', 'address_proof_document')


class user_avatar_form(forms.ModelForm):

    avatar_id = forms.ChoiceField(choices=Avatar, required=False)

    class Meta:
        model = user_avatar
        fields = ("avatar_id", 'avatar_image')


class DefaultAvatarForm(forms.ModelForm):

    class Meta:
        model = DefaultAvatar
        fields = ('avatar', )
