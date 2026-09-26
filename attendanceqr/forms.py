from django import forms
from .models import Peserta

class UploadPesertaForm(forms.ModelForm):
    class Meta:
        model = Peserta
        fields = [
            'no_siri',
            'nama',
            'no_kp',
            'no_telefon',
            'alamat',
            'mukim',
            'event'
        ]
        labels = {
            'no_siri': '🔖 No Siri',
            'nama': '👤 Nama Peserta',
            'no_kp': '🆔 No KP',
            'no_telefon': '📞 No Telefon',
            'alamat': '🏠 Alamat',
            'mukim': '🌍 Mukim',
            'event': '📅 Event',
        }
        widgets = {
            'no_siri': forms.TextInput(attrs={'class':'form-control form-control-sm'}),
            'nama': forms.TextInput(attrs={'class':'form-control form-control-sm'}),
            'no_kp': forms.TextInput(attrs={'class':'form-control form-control-sm'}),
            'no_telefon': forms.TextInput(attrs={'class':'form-control form-control-sm'}),
            'alamat': forms.Textarea(attrs={'class':'form-control form-control-sm','rows':3}),
            'mukim': forms.TextInput(attrs={'class':'form-control form-control-sm'}),
            'event': forms.Select(attrs={'class':'form-control form-control-sm'}),
        }

    # Validation untuk No KP
    def clean_no_kp(self):
        no_kp = self.cleaned_data.get('no_kp')
        if no_kp and not no_kp.replace("-", "").isdigit():
            raise forms.ValidationError("No KP mesti nombor sahaja (boleh ada '-').")
        return no_kp

    # Validation untuk No Telefon
    def clean_no_telefon(self):
        no_telefon = self.cleaned_data.get('no_telefon')
        if no_telefon and not no_telefon.replace("-", "").isdigit():
            raise forms.ValidationError("No Telefon mesti nombor sahaja (boleh ada '-').")
        return no_telefon

    # Validation untuk No Siri (optional)
    def clean_no_siri(self):
        no_siri = self.cleaned_data.get('no_siri')
        if no_siri and not no_siri.isalnum():
            raise forms.ValidationError("No Siri mesti huruf/nombor sahaja.")
        return no_siri
