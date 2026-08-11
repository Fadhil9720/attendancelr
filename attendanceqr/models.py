from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Event(models.Model):
    nama = models.CharField(max_length=200)
    tempat = models.CharField(max_length=200, blank=True, null=True)
    tarikh = models.DateField(blank=True, null=True)
    masa = models.CharField(max_length=100, blank=True, null=True)  # tambahan kalau masa sama untuk semua

# Tambah field tahun
    TAHUN_CHOICES = [(str(y), str(y)) for y in range(2026, 2030)]  # 2024 hingga 2030
    tahun = models.CharField(max_length=4, choices=TAHUN_CHOICES, default="2026")


    def __str__(self):
        return f"{self.nama} - {self.tempat or 'Tempat belum ditetapkan'}"


HUBUNGAN_CHOICES = [
    ("Suami/Isteri", "Suami/Isteri"),
    ("Anak", "Anak"),
    ("Adik-Beradik", "Adik-Beradik"),
    ("Rakan", "Rakan"),
    ("Lain-lain", "Lain-lain"),
]

class Peserta(models.Model):
    no_siri = models.CharField(max_length=50)
    nama = models.CharField(max_length=200)
    no_kp = models.CharField(max_length=20, null=True, blank=True)
    no_telefon = models.CharField(max_length=20, null=True, blank=True)
    alamat = models.TextField(null=True, blank=True)
    mukim = models.CharField(max_length=100, null=True, blank=True)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, null=True, blank=True)
    tahun = models.CharField(max_length=4, null=True, blank=True)

    hubungan = models.CharField(max_length=100, choices=HUBUNGAN_CHOICES, null=True, blank=True)
    nama_wakil = models.CharField(max_length=200, null=True, blank=True)
    no_kp_wakil = models.CharField(max_length=20, null=True, blank=True)

    STATUS_CHOICES = [
        ("P", "Hadir Sendiri"),
        ("W", "Wakil Hadir"),
    ]
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, null=True, blank=True)
    tarikh_masa = models.DateTimeField(null=True, blank=True)  # masa slot khusus peserta

    def __str__(self):
        return f"{self.nama} ({self.no_siri})"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["no_siri", "event"], name="unique_no_siri_event"),
            models.UniqueConstraint(fields=["no_kp", "event"], name="unique_no_kp_event"),
            models.UniqueConstraint(fields=["no_kp_wakil", "event"], name="unique_no_kp_wakil_event"),
        ]


class Kehadiran(models.Model):
    STATUS_CHOICES = [
        ("P", "Hadir Sendiri"),
        ("W", "Wakil Hadir"),
    ]
    peserta = models.OneToOneField(Peserta, on_delete=models.CASCADE, related_name="kehadiran")
    status = models.CharField(max_length=1, choices=STATUS_CHOICES)
    masa = models.DateTimeField(default=timezone.now)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    qr_path = models.CharField(max_length=255, null=True, blank=True)  # simpan path QR imej

    def __str__(self):
        return f"{self.peserta.nama} - {self.get_status_display()} ({self.masa.strftime('%d/%m/%Y %H:%M')})"

    class Meta:
        ordering = ["-masa"]


class Pegawai(models.Model):
    nama = models.CharField(max_length=200)
    jawatan = models.CharField(max_length=200)
    tandatangan = models.ImageField(upload_to="tandatangan/", null=True, blank=True)

    def __str__(self):
        return f"{self.nama} - {self.jawatan}"
