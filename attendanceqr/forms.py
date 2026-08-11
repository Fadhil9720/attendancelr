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
        # Tambah labels di sini
        labels = {
            'no_siri': '🔖 No Siri',
            'nama': '👤 Nama Peserta',
            'no_kp': '🆔 No KP',
            'no_telefon': '📞 No Telefon',
            'alamat': '🏠 Alamat',
            'mukim': '🌍 Mukim',
            'event': '📅 Event',
        }
        # Optional: tambah widgets untuk styling
        widgets = {
            'alamat': forms.Textarea(attrs={'class':'form-control form-control-sm','rows':3}),
            'event': forms.Select(attrs={'class':'form-control form-control-sm'}),
        }

    # Tambah method clean_xxx di luar class Meta, tapi masih dalam class form
    def clean_no_kp(self):
        no_kp = self.cleaned_data.get('no_kp')
        if no_kp and not no_kp.isdigit():
            raise forms.ValidationError("No KP mesti nombor sahaja.")
        return no_kp
