from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.db.models import Prefetch
from zoneinfo import ZoneInfo

import pandas as pd
from reportlab.pdfgen import canvas
from openpyxl.utils import get_column_letter

from .models import Event, Peserta, Kehadiran
from .forms import UploadPesertaForm


from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins
from django.http import HttpResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from .models import Peserta, Event
import os, qrcode
from django.conf import settings
from django.shortcuts import redirect
from django.contrib import messages
from .models import Peserta, Kehadiran

from django.http import HttpResponse
from django.template.loader import render_to_string
from weasyprint import HTML
from .models import Event, Peserta, Pegawai
import csv
from django.urls import reverse
from django.utils import timezone
import pytz
import datetime
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from reportlab.pdfgen import canvas
from attendanceqr.models import Peserta


from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from .models import Peserta, Event

@login_required
def dashboard(request):
    # baca dari GET atau session
    tahun = request.GET.get('tahun') or request.session.get('tahun')
    event_id = request.GET.get('event_id')  # gunakan event_id konsisten
    query = request.GET.get('q', '')

    # senarai tahun untuk dropdown (2026–2031)
    years = [str(y) for y in range(2026, 2032)]

    # auto set tahun semasa jika belum dipilih
    if not tahun:
        current_year = str(datetime.date.today().year)
        if current_year in years:
            tahun = current_year
            request.session['tahun'] = tahun

    # simpan pilihan dalam session
    if tahun is not None:
        request.session['tahun'] = tahun

    # logik event_id: kalau GET ada, simpan; kalau kosong string, reset
    if event_id is not None:  # user submit filter
        request.session['event_id'] = event_id
    else:
        event_id = request.session.get('event_id')

    # senarai event sentiasa penuh
    events = Event.objects.all().order_by("nama")

    # filter peserta ikut tahun + event
    peserta = Peserta.objects.all()
    if tahun:
        peserta = peserta.filter(tahun=tahun)

    if event_id:  # hanya filter kalau ada event_id
        peserta = peserta.filter(event_id=event_id)
        selected_event = event_id
    else:
        selected_event = None  # bermakna Semua Event

    # Upload file peserta
    if request.method == "POST" and request.FILES.get("file"):
        event_id_upload = request.POST.get("event_id")
        tahun_upload = request.session.get("tahun")
        if not event_id_upload or not tahun_upload:
            messages.error(request, "Sila pilih tahun dan event sebelum upload.")
            return redirect("dashboard")

        file = request.FILES["file"]
        fs = FileSystemStorage()
        filename = fs.save(file.name, file)
        file_path = fs.path(filename)

        try:
            if filename.endswith(".csv"):
                df = pd.read_csv(file_path, dtype={"NO SIRI": str})
            else:
                df = pd.read_excel(file_path, dtype={"NO SIRI": str})

            skipped = 0
            for _, row in df.iterrows():
                nosiri = row.get("NO SIRI") or row.get("No Siri")
                if not nosiri:
                    skipped += 1
                    continue

                Peserta.objects.update_or_create(
                    no_siri=nosiri,
                    event_id=event_id_upload,
                    tahun=tahun_upload,
                    defaults={
                        "nama": row.get("NAMA") or row.get("Nama") or "",
                        "no_kp": row.get("NO KP") or row.get("No KP") or "",
                        "no_telefon": row.get("NO TELEFON") or row.get("No Telefon") or "",
                        "alamat": row.get("ALAMAT") or row.get("Alamat") or "",
                        "mukim": row.get("MUKIM") or row.get("Mukim") or "",
                    }
                )

            msg = f"Data uploaded successfully! ({len(df)-skipped} rows imported"
            if skipped:
                msg += f", {skipped} rows skipped)"
                messages.warning(request, msg)
            else:
                msg += ")"
                messages.success(request, msg)

        except Exception as e:
            messages.error(request, f"Error uploading file: {e}")

        return redirect("dashboard")

    # search peserta
    if query:
        peserta = peserta.filter(
            Q(nama__icontains=query) |
            Q(no_siri__icontains=query)
        )

    kehadiran = Kehadiran.objects.filter(peserta__in=peserta).select_related('peserta', 'user')

    total = peserta.count()
    hadir = kehadiran.filter(status__in=['P', 'W']).count()
    hadir_sendiri = kehadiran.filter(status='P').count()
    wakil_hadir = kehadiran.filter(status='W').count()
    tidak_hadir = total - hadir

    peruntukan = total * 300
    jumlah_rm_hadir = hadir * 300
    baki_rm_th = tidak_hadir * 300

    context = {
        'events': events,
        'years': years,
        'selected_tahun': tahun,
        'selected_event': selected_event,  # None = Semua Event
        'kehadiran': Paginator(kehadiran, 10).get_page(request.GET.get("page")),
        'total': total,
        'hadir': hadir,
        'hadir_sendiri': hadir_sendiri,
        'wakil_hadir': wakil_hadir,
        'tidak_hadir': tidak_hadir,
        'peruntukan': peruntukan,
        'jumlah_rm_hadir': jumlah_rm_hadir,
        'baki_rm_th': baki_rm_th,
        'peruntukan_fmt': f"{peruntukan:,.2f}",
        'jumlah_rm_hadir_fmt': f"{jumlah_rm_hadir:,.2f}",
        'baki_rm_th_fmt': f"{baki_rm_th:,.2f}",
        'hadir_percent': (hadir / total) * 100 if total > 0 else 0,
        'tidak_hadir_percent': (tidak_hadir / total) * 100 if total > 0 else 0,
        'query': query,
    }
    return render(request, 'attendanceqr/dashboard.html', context)


@login_required
def scan_check(request):
    years = [str(y) for y in range(2026, 2032)]
    tahun = request.GET.get("tahun") or request.session.get("tahun")
    if tahun:
        request.session["tahun"] = tahun

    if request.method == "POST":
        no_siri = request.POST.get("no_siri", "").strip()
        event_id = request.POST.get("event_id")

        try:
            event = Event.objects.get(id=event_id)
        except Event.DoesNotExist:
            return JsonResponse({"success": False, "error": "Event tidak ditemui"})

        try:
            peserta = Peserta.objects.get(no_siri=no_siri, event=event, tahun=tahun)
        except Peserta.DoesNotExist:
            return JsonResponse({"success": False, "error": "Peserta tidak ditemui untuk event/tahun ini"})

        # Guard: hanya peserta dengan status None boleh proceed
        if peserta.status in ["P", "W"]:
            return JsonResponse({"success": False, "error": "Peserta sudah direkod hadir"})

        # Hanya return data peserta, jangan create Kehadiran
        return JsonResponse({
            "success": True,
            "no_siri": peserta.no_siri,
            "peserta": peserta.nama,
            "no_kp": peserta.no_kp,
            "no_telefon": peserta.no_telefon,
            "alamat": peserta.alamat,
            "mukim": peserta.mukim,
        })

    # GET request sama macam sebelum ini...
    events = Event.objects.all()
    jumlah_p = jumlah_w = jumlah_tidak_hadir = 0
    participants = []
    kehadiran_list = []

    if "event" in request.GET:
        event_id = request.GET.get("event")
        try:
            event = Event.objects.get(id=event_id)
            participants = Peserta.objects.filter(event=event)
            if tahun:
                participants = participants.filter(tahun=tahun)

            jumlah_p = participants.filter(status="P").count()
            jumlah_w = participants.filter(status="W").count()
            jumlah_tidak_hadir = participants.filter(status__isnull=True).count()

            qs = Kehadiran.objects.filter(
                peserta__event=event,
                peserta__tahun=tahun,
                status__in=["P", "W"]
            ).select_related("peserta", "user").order_by("-masa")

            paginator = Paginator(qs, 10)
            page_number = request.GET.get("page")
            kehadiran_list = paginator.get_page(page_number)

        except Event.DoesNotExist:
            pass

    return render(request, "attendanceqr/scan.html", {
        "events": events,
        "years": years,
        "selected_tahun": tahun,
        "jumlah_p": jumlah_p,
        "jumlah_w": jumlah_w,
        "jumlah_tidak_hadir": jumlah_tidak_hadir,
        "participants": participants,
        "kehadiran_list": kehadiran_list,
    })


@login_required
@require_POST
def save_peserta(request):
    event_id = request.POST.get("event")  # ambil dari hidden input "event"
    no_siri = request.POST.get("no_siri", "").strip()
    status = request.POST.get("status")
    tahun = request.session.get("tahun")

    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return JsonResponse({"success": False, "error": "Event tidak ditemui"})

    try:
        peserta = Peserta.objects.get(no_siri=no_siri, event=event, tahun=tahun)
    except Peserta.DoesNotExist:
        return JsonResponse({"success": False, "error": "Peserta tidak ditemui untuk event/tahun ini"})

    # Guard: hanya peserta dengan status None boleh proceed
    if peserta.status in ["P", "W"]:
        return JsonResponse({"success": False, "error": "Peserta sudah direkod hadir"})

    # Data wakil
    nama_wakil = request.POST.get("nama_wakil")
    no_kp_wakil = request.POST.get("no_kp_wakil")
    hubungan = request.POST.get("hubungan")

    if status == "W":
        peserta.nama_wakil = nama_wakil
        peserta.no_kp_wakil = no_kp_wakil
        peserta.hubungan = hubungan
    else:
        peserta.nama_wakil = None
        peserta.no_kp_wakil = None
        peserta.hubungan = None

    peserta.status = status
    peserta.tarikh_masa = timezone.now()
    peserta.save()

    kh, _ = Kehadiran.objects.update_or_create(
        peserta=peserta,
        defaults={
            "status": status,
            "masa": peserta.tarikh_masa,
            "user": request.user
        }
    )

    return JsonResponse({
        "success": True,
        "no_siri": peserta.no_siri,
        "peserta": peserta.nama,
        "no_kp": peserta.no_kp,
        "no_telefon": peserta.no_telefon,
        "alamat": peserta.alamat,
        "mukim": peserta.mukim,
        "status": kh.status,
        "masa": kh.masa.strftime("%d/%m/%Y %H:%M"),
        "user": kh.user.username if kh.user else "",
        "nama_wakil": peserta.nama_wakil,
        "no_kp_wakil": peserta.no_kp_wakil,
        "hubungan": peserta.hubungan,
        "jumlah_p": Peserta.objects.filter(event=event, tahun=tahun, status="P").count(),
        "jumlah_w": Peserta.objects.filter(event=event, tahun=tahun, status="W").count(),
        "jumlah_tidak_hadir": Peserta.objects.filter(event=event, tahun=tahun, status__isnull=True).count(),
        "resit_url": reverse("resit_view", args=[kh.id]),
    })



@login_required
def resit_view(request, kehadiran_id):
    kh = get_object_or_404(Kehadiran, id=kehadiran_id)
    peserta = kh.peserta

    # Tukar masa ke zon Malaysia
    malaysia_tz = pytz.timezone("Asia/Kuala_Lumpur")
    masa_myt = kh.masa.astimezone(malaysia_tz)

    return render(request, "attendanceqr/resit.html", {
        "event": peserta.event,
        "event_id": peserta.event.id,
        "no_siri": peserta.no_siri,
        "nama": peserta.nama,
        "no_kp": peserta.no_kp,  # sentiasa pass No KP peserta
        "status": "SENDIRI" if kh.status == "P" else "WAKIL",
        "wakil": peserta.nama_wakil,
        "no_kp_wakil": peserta.no_kp_wakil,
        "masa": masa_myt.strftime("%d/%m/%Y %H:%M"),
        "user": kh.user.username if kh.user else "",
    })



from datetime import date
from django.db.models import Q
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Event, Peserta   # <-- betulkan sini, guna Peserta

# ---------------- Util Functions ----------------
def kira_jantina(no_kp):
    try:
        last_digit = int(no_kp[-1])
        return "Lelaki" if last_digit % 2 == 1 else "Perempuan"
    except:
        return None

def kira_umur(no_kp):
    try:
        yy = int(no_kp[0:2])
        mm = int(no_kp[2:4])
        dd = int(no_kp[4:6])

        tahun_lahir = yy + (1900 if yy >= 50 else 2000)
        tarikh_lahir = date(tahun_lahir, mm, dd)

        today = date.today()
        umur = today.year - tarikh_lahir.year - (
            (today.month, today.day) < (tarikh_lahir.month, tarikh_lahir.day)
        )
        return umur
    except:
        return None

# ---------------- Views ----------------
@login_required
def peserta_list(request):
    years = [str(y) for y in range(2026, 2032)]
    tahun = request.GET.get("tahun") or request.session.get("tahun")
    if tahun:
        request.session["tahun"] = tahun

    selected_event_id = request.GET.get("event_id")
    search_query = request.GET.get("q", "")

    events = Event.objects.all()
    peserta = Peserta.objects.all().select_related("event")   # <-- betulkan sini juga

    if tahun:
        peserta = peserta.filter(event__tarikh__year=tahun)

    if selected_event_id and selected_event_id.isdigit():
        peserta = peserta.filter(event_id=int(selected_event_id))
        selected_event_id = int(selected_event_id)
    else:
        selected_event_id = None

    if search_query:
        peserta = peserta.filter(
            Q(nama__icontains=search_query) |
            Q(no_siri__icontains=search_query) |
            Q(no_kp__icontains=search_query)
        )

    total = peserta.count()
    jumlah_sendiri = peserta.filter(status="P").count() if hasattr(peserta.model, "status") else 0
    jumlah_wakil = peserta.filter(status="W").count() if hasattr(peserta.model, "status") else 0
    jumlah_belum = total - (jumlah_sendiri + jumlah_wakil)

    if total > 0:
        peratus_sendiri = (jumlah_sendiri / total) * 100
        peratus_wakil = (jumlah_wakil / total) * 100
        peratus_belum = (jumlah_belum / total) * 100
    else:
        peratus_sendiri = peratus_wakil = peratus_belum = 0

    # ---------------- Analisa Jantina & Umur ----------------
    lelaki = perempuan = 0
    umur_bawah_20 = umur_20_35 = umur_35_50 = umur_50_60 = umur_61_plus = umur_unknown = 0
    unknown_list = []

    for p in peserta:
        jantina = kira_jantina(p.no_kp)
        umur = kira_umur(p.no_kp)

        if jantina == "Lelaki":
            lelaki += 1
        elif jantina == "Perempuan":
            perempuan += 1

        if umur is not None:
            if umur < 20:
                umur_bawah_20 += 1
            elif 20 <= umur <= 35:
                umur_20_35 += 1
            elif 36 <= umur <= 50:
                umur_35_50 += 1
            elif 51 <= umur <= 60:
                umur_50_60 += 1
            elif umur >= 61:
                umur_61_plus += 1
        else:
            umur_unknown += 1
            unknown_list.append(p)

    # ---------------- Kiraan Peratus ----------------
    if total > 0:
        peratus_lelaki = (lelaki / total) * 100
        peratus_perempuan = (perempuan / total) * 100
        peratus_bawah_20 = (umur_bawah_20 / total) * 100
        peratus_20_35 = (umur_20_35 / total) * 100
        peratus_35_50 = (umur_35_50 / total) * 100
        peratus_50_60 = (umur_50_60 / total) * 100
        peratus_61_plus = (umur_61_plus / total) * 100
        peratus_unknown = (umur_unknown / total) * 100
    else:
        peratus_lelaki = peratus_perempuan = 0
        peratus_bawah_20 = peratus_20_35 = peratus_35_50 = peratus_50_60 = peratus_61_plus = peratus_unknown = 0

    paginator = Paginator(peserta, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "attendanceqr/peserta.html", {
        "page_obj": page_obj,
        "events": events,
        "years": years,
        "selected_tahun": tahun,
        "selected_event_id": selected_event_id,
        "search_query": search_query,
        "jumlah_sendiri": jumlah_sendiri,
        "jumlah_wakil": jumlah_wakil,
        "jumlah_belum": jumlah_belum,
        "total": total,
        "peratus_sendiri": peratus_sendiri,
        "peratus_wakil": peratus_wakil,
        "peratus_belum": peratus_belum,
        "lelaki": lelaki,
        "perempuan": perempuan,
        "umur_bawah_20": umur_bawah_20,
        "umur_20_35": umur_20_35,
        "umur_35_50": umur_35_50,
        "umur_50_60": umur_50_60,
        "umur_61_plus": umur_61_plus,
        "umur_unknown": umur_unknown,
        "peratus_lelaki": peratus_lelaki,
        "peratus_perempuan": peratus_perempuan,
        "peratus_bawah_20": peratus_bawah_20,
        "peratus_20_35": peratus_20_35,
        "peratus_35_50": peratus_35_50,
        "peratus_50_60": peratus_50_60,
        "peratus_61_plus": peratus_61_plus,
        "peratus_unknown": peratus_unknown,
        "unknown_list": unknown_list,   # senarai peserta umur unknown
    })


# ---------------- Upload Peserta ----------------
@login_required
def upload_peserta(request):
    if request.method == "POST":
        form = UploadPesertaForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("peserta_list")
    else:
        form = UploadPesertaForm()
    return render(request, "attendanceqr/upload_peserta.html", {"form": form})


# ---------------- Auth ----------------

MASTER_PASSWORD = "alr2630"  # password umum untuk semua peserta

def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        # Cuba authenticate admin
        user = authenticate(username=username, password=password)
        if user:
            login(request, user)
            return redirect('/')

        # Kalau password sama dengan master password
        if password == MASTER_PASSWORD:
            # Dapatkan atau cipta user umum
            peserta_user, _ = User.objects.get_or_create(username=username)
            # Tak perlu check password, terus login
            login(request, peserta_user)
            return redirect('/')

    return render(request, 'attendanceqr/login.html')


def logout_view(request):
    logout(request)
    return redirect('/login/')


# ---------------- Report & Export ----------------

@login_required
def report(request):
    years = [str(y) for y in range(2026, 2032)]
    tahun = request.GET.get("tahun") or request.session.get("tahun")
    if tahun:
        request.session["tahun"] = tahun

    selected_event_id = request.GET.get("event_id")
    search_query = request.GET.get("q", "")
    filter_status = request.GET.get("filter")

    events = Event.objects.all()
    peserta = Peserta.objects.all().select_related("event")

    # tapis ikut tahun
    if tahun:
        peserta = peserta.filter(tahun=tahun)

    # tapis ikut event
    if selected_event_id and selected_event_id.isdigit():
        peserta = peserta.filter(event_id=int(selected_event_id))
        selected_event_id = int(selected_event_id)
    else:
        selected_event_id = None

    # search
    if search_query:
        peserta = peserta.filter(
            Q(nama__icontains=search_query) |
            Q(no_siri__icontains=search_query) |
            Q(no_kp__icontains=search_query) |
             Q(mukim__icontains=search_query)       
        )

    # filter ikut card statistik
    if filter_status == "sendiri":
        peserta = peserta.filter(status="P")
    elif filter_status == "wakil":
        peserta = peserta.filter(status="W")
    elif filter_status == "belum":
        peserta = peserta.exclude(status__in=["P", "W"])

    total = peserta.count()
    jumlah_sendiri = peserta.filter(status="P").count()
    jumlah_wakil = peserta.filter(status="W").count()
    jumlah_belum = total - (jumlah_sendiri + jumlah_wakil)

    if total > 0:
        peratus_sendiri = (jumlah_sendiri / total) * 100
        peratus_wakil = (jumlah_wakil / total) * 100
        peratus_belum = (jumlah_belum / total) * 100
    else:
        peratus_sendiri = peratus_wakil = peratus_belum = 0

    paginator = Paginator(peserta, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "attendanceqr/report.html", {
        "page_obj": page_obj,
        "events": events,
        "years": years,
        "selected_tahun": tahun,
        "selected_event_id": selected_event_id,
        "search_query": search_query,
        "filter_status": filter_status,
        "jumlah_sendiri": jumlah_sendiri,
        "jumlah_wakil": jumlah_wakil,
        "jumlah_belum": jumlah_belum,
        "total": total,
        "peratus_sendiri": peratus_sendiri,
        "peratus_wakil": peratus_wakil,
        "peratus_belum": peratus_belum,
    })



from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from .models import Peserta, Event

@login_required
def export_excel(request):
    tahun = request.GET.get("tahun") or request.session.get("tahun")
    event_id = request.GET.get("event_id")

    peserta_qs = Peserta.objects.all()
    if tahun:
        peserta_qs = peserta_qs.filter(tahun=tahun)

    event = None
    if event_id and event_id.isdigit():
        peserta_qs = peserta_qs.filter(event_id=int(event_id))
        event = Event.objects.filter(id=int(event_id)).first()

    wb = Workbook()
    tarikh_malaysia = timezone.localtime(timezone.now())

    # Info event
    nama_event = event.nama if event else "SEMUA EVENT"
    tempat_event = event.tempat if event and event.tempat else "TEMPAT BELUM DITETAPKAN"
    tajuk_report = f"{nama_event} – {tempat_event}"

    # Helper untuk header
    def add_header(ws, title, merge_range):
        ws.merge_cells(merge_range)
        ws[merge_range.split(":")[0]] = title
        ws[merge_range.split(":")[0]].font = Font(size=14, bold=True)
        ws[merge_range.split(":")[0]].alignment = Alignment(horizontal="center")

    # --- Worksheet 1: Full Report ---
    ws_full = wb.active
    ws_full.title = "Full Report"
    add_header(ws_full, "LAPORAN PENUH PESERTA", "A1:M1")
    add_header(ws_full, f"{tajuk_report}", "A2:M2")
    add_header(ws_full, f"TARIKH REPORT: {tarikh_malaysia.strftime('%d/%m/%Y %H:%M')}", "A3:M3")
    add_header(ws_full, "DISEDIAKAN OLEH: SEKSYEN KORPORAT SOSIAL", "A4:M4")

    headers_full = [
        "BIL","NO SIRI","NAMA","NO KP","NO TELEFON","ALAMAT","MUKIM",
        "HUBUNGAN","NAMA WAKIL","NO KP WAKIL","TARIKH/MASA","STATUS","USER"
    ]
    ws_full.append(headers_full)

    header_fill = PatternFill(start_color="1976D2", end_color="1976D2", fill_type="solid")
    for col in range(1, len(headers_full)+1):
        cell = ws_full.cell(row=6, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.fill = header_fill
        cell.border = Border(left=Side(style="thin"), right=Side(style="thin"),
                             top=Side(style="thin"), bottom=Side(style="thin"))

    for i, p in enumerate(peserta_qs, start=1):
        username = ""
        if hasattr(p, "kehadiran") and p.kehadiran and p.kehadiran.user:
            username = p.kehadiran.user.username

        row = [
            i, p.no_siri, p.nama, p.no_kp, p.no_telefon, p.alamat, p.mukim,
            p.hubungan, p.nama_wakil, p.no_kp_wakil,
            p.tarikh_masa.strftime("%d/%m/%Y %H:%M") if p.tarikh_masa else "",
            p.status or "",
            username
        ]
        row = [val.upper() if isinstance(val, str) else val for val in row]
        ws_full.append(row)

    ws_full.append([])
    ws_full.append(["", "", "", "", "", f"JUMLAH PESERTA: {peserta_qs.count()}"])
    ws_full.cell(row=ws_full.max_row, column=6).font = Font(bold=True)

    # --- Worksheet 2: Peserta Hadir ---
    ws_hadir = wb.create_sheet(title="Peserta Hadir")
    add_header(ws_hadir, "SENARAI PESERTA HADIR", "A1:M1")
    add_header(ws_hadir, f"{tajuk_report}", "A2:M2")
    add_header(ws_hadir, f"TARIKH REPORT: {tarikh_malaysia.strftime('%d/%m/%Y %H:%M')}", "A3:M3")
    add_header(ws_hadir, "DISEDIAKAN OLEH: SEKSYEN KORPORAT SOSIAL", "A4:M4")

    ws_hadir.append(headers_full)
    header_fill_hadir = PatternFill(start_color="00C853", end_color="00C853", fill_type="solid")
    for col in range(1, len(headers_full)+1):
        cell = ws_hadir.cell(row=6, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.fill = header_fill_hadir
        cell.border = Border(left=Side(style="thin"), right=Side(style="thin"),
                             top=Side(style="thin"), bottom=Side(style="thin"))

    peserta_hadir = peserta_qs.filter(status__in=['P','W'])
    for i, p in enumerate(peserta_hadir, start=1):
        username = ""
        if hasattr(p, "kehadiran") and p.kehadiran and p.kehadiran.user:
            username = p.kehadiran.user.username

        row = [
            i, p.no_siri, p.nama, p.no_kp, p.no_telefon, p.alamat, p.mukim,
            p.hubungan, p.nama_wakil, p.no_kp_wakil,
            p.tarikh_masa.strftime("%d/%m/%Y %H:%M") if p.tarikh_masa else "",
            p.status or "TIADA STATUS",
            username
        ]
        row = [val.upper() if isinstance(val, str) else val for val in row]
        ws_hadir.append(row)

    ws_hadir.append([])
    ws_hadir.append(["", "", "", "", "", f"JUMLAH PESERTA HADIR: {peserta_hadir.count()}"])
    ws_hadir.cell(row=ws_hadir.max_row, column=6).font = Font(bold=True)

    # --- Worksheet 3: Peserta Tidak Hadir ---
    ws_tidak = wb.create_sheet(title="Peserta Tidak Hadir")
    add_header(ws_tidak, "SENARAI PESERTA TIDAK HADIR", "A1:H1")
    add_header(ws_tidak, f"{tajuk_report}", "A2:H2")
    add_header(ws_tidak, f"TARIKH REPORT: {tarikh_malaysia.strftime('%d/%m/%Y %H:%M')}", "A3:H3")
    add_header(ws_tidak, "DISEDIAKAN OLEH: SEKSYEN KORPORAT SOSIAL", "A4:H4")

    headers_tidak = ["BIL","NO SIRI","NAMA","NO K/P","NO TELEFON","ALAMAT","MUKIM","TANDATANGAN"]
    ws_tidak.append(headers_tidak)

    header_fill_tidak = PatternFill(start_color="D50000", end_color="D50000", fill_type="solid")
    for col in range(1, len(headers_tidak)+1):
        cell = ws_tidak.cell(row=6, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.fill = header_fill_tidak
        cell.border = Border(left=Side(style="thin"), right=Side(style="thin"),
                             top=Side(style="thin"), bottom=Side(style="thin"))

    peserta_tidak = peserta_qs.exclude(status__in=['P','W'])
    for i, p in enumerate(peserta_tidak, start=1):
        row = [i, p.no_siri, p.nama, p.no_kp, p.no_telefon, p.alamat, p.mukim, ""]
        row = [val.upper() if isinstance(val, str) else val for val in row]
        ws_tidak.append(row)

    ws_tidak.append([])
    ws_tidak.append(["", "", "", "", f"JUMLAH PESERTA TIDAK HADIR: {peserta_tidak.count()}"])
    ws_tidak.cell(row=ws_tidak.max_row, column=5).font = Font(bold=True)

        # --- Worksheet 4: Kenyataan Kewangan ---
    ws_kewangan = wb.create_sheet(title="Kenyataan Kewangan")
    add_header(ws_kewangan, "KENYATAAN PEMBAYARAN AGIHAN LADANG RAKYAT", "A1:E1")
    add_header(ws_kewangan, f"{nama_event} – {tempat_event} Tahun {tahun}", "A2:E2")

    jumlah_peserta = peserta_qs.count()
    peserta_hadir = peserta_qs.filter(status='P')
    wakil_hadir = peserta_qs.filter(status='W')
    jumlah_hadir = peserta_hadir.count() + wakil_hadir.count()
    peserta_tidak = peserta_qs.exclude(status__in=['P','W'])
    jumlah_tidak = peserta_tidak.count()

    # Anggap setiap peserta dapat RM300 (boleh adjust ikut logik sebenar)
    kadar = 300
    ws_kewangan.append(["PERUNTUKAN (ORANG)", jumlah_peserta])
    ws_kewangan.append(["PERUNTUKAN (RM)", f"RM{jumlah_peserta*kadar:,.2f}"])
    ws_kewangan.append([])

    ws_kewangan.append(["KEHADIRAN PESERTA", peserta_hadir.count(), f"RM{peserta_hadir.count()*kadar:,.2f}"])
    ws_kewangan.append(["KEHADIRAN WAKIL", wakil_hadir.count(), f"RM{wakil_hadir.count()*kadar:,.2f}"])
    ws_kewangan.append(["JUMLAH HADIR", jumlah_hadir, f"RM{jumlah_hadir*kadar:,.2f}"])
    ws_kewangan.append([])
    ws_kewangan.append(["TIDAK HADIR", jumlah_tidak, f"RM{jumlah_tidak*kadar:,.2f}"])
    ws_kewangan.append([])

    ws_kewangan.append(["DISAHKAN OLEH:"])
    ws_kewangan.append(["TANDATANGAN (WAKIL KEWANGAN)"])
    ws_kewangan.append(["NAMA :", "", "NO K/P :", "", "JAWATAN :"])
    ws_kewangan.append(["TARIKH :", tarikh_malaysia.strftime("%d/%m/%Y")])

    # --- Worksheet 5: Pengesahan Daerah ---
    ws_daerah = wb.create_sheet(title="Pengesahan Daerah")
    add_header(ws_daerah, "PENGESAHAN PEJABAT DAERAH", "A1:E1")
    add_header(ws_daerah, f"Program Agihan Ladang Rakyat – {nama_event} ({tempat_event}) Tahun {tahun}", "A2:E2")

    ws_daerah.append(["AGIHAN SUMBANGAN PROGRAM AGIHAN LADANG RAKYAT"])
    ws_daerah.append([])
    ws_daerah.append(["Saya, (Wakil Pejabat Daerah dan Penandatangan di bawah) mengesahkan telah menerima dokumen berikut dari pihak Perak SADC:"])
    ws_daerah.append([f"i) Senarai nama Penerima agihan yang tidak hadir semasa Majlis Agihan pada {tarikh_malaysia.strftime('%d/%m/%Y')} berjumlah {jumlah_tidak} orang."])
    ws_daerah.append([f"ii) {jumlah_tidak} Sampul (yang berisi wang sumbangan)"])
    ws_daerah.append([])
    ws_daerah.append(["Diterima oleh: __________________________   *COP JAWATAN"])
    ws_daerah.append(["Tandatangan (Wakil Pejabat Daerah)"])
    ws_daerah.append(["Nama :", "", "No K/P :", "", "Tarikh :"])

    # Auto-size semua sheet
    for ws in [ws_full, ws_hadir, ws_tidak, ws_kewangan, ws_daerah]:
        for col in ws.columns:
            max_length = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max_length + 2

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="laporan_event.xlsx"'
    wb.save(response)
    return response



@login_required
def event_list(request):
    tahun = request.GET.get("tahun")  # ambil tahun dari URL ?tahun=2026
    events = Event.objects.all().order_by("tarikh")

    if tahun:
        events = events.filter(tahun=tahun)  # tapis ikut tahun

    return render(request, "attendanceqr/event_list.html", {
        "events": events,
        "selected_tahun": tahun,
    })


@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    years = [str(y) for y in range(2026, 2032)]  # 2024 hingga 2030
    if request.method == "POST":
        event.tempat = request.POST.get("tempat")
        event.tarikh = request.POST.get("tarikh")
        event.tahun = request.POST.get("tahun")
        event.save()
        messages.success(request, "Event berjaya dikemaskini!")
        return redirect("dashboard")
    return render(request, "attendanceqr/edit_event.html", {
        "event": event,
        "years": years,
    })

# ---------------- Peserta CRUD ----------------
@login_required
def edit_peserta(request, pk):
    peserta = get_object_or_404(Peserta, pk=pk)
    if request.method == "POST":
        form = UploadPesertaForm(request.POST, instance=peserta)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Peserta berjaya dikemaskini!")
            return redirect("peserta_list")
        else:
            messages.error(request, "❌ Ada masalah pada borang, sila semak semula.")
    else:
        form = UploadPesertaForm(instance=peserta)

    return render(request, "attendanceqr/edit_peserta.html", {"form": form})


@login_required
def delete_peserta(request, pk):
    peserta = get_object_or_404(Peserta, pk=pk)
    peserta.delete()
    return redirect("peserta_list")


@login_required
def delete_event_upload(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    Peserta.objects.filter(event=event).delete()
    messages.success(request, f"Semua data peserta untuk event '{event.nama}' telah dipadam.")
    return redirect("dashboard")


def export_peserta_excel(request, event_id):
    peserta_list = Peserta.objects.filter(event_id=event_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="peserta_event{event_id}.csv"'

    writer = csv.writer(response)
    # Header
    writer.writerow(["NO SIRI", "NAMA", "NO KP", "NO TELEFON", "ALAMAT", "MUKIM", "qr_path"])

    for p in peserta_list:
        # Buat URL penuh QR
        if hasattr(p, "kehadiran") and p.kehadiran.qr_path:
            qr_url = request.build_absolute_uri(settings.MEDIA_URL + p.kehadiran.qr_path)
        else:
            qr_url = ""

        # Pastikan no_siri kekal dengan leading zero
        no_siri = str(p.no_siri).zfill(3)

        writer.writerow([no_siri, p.nama, p.no_kp, p.no_telefon, p.alamat, p.mukim, qr_url])

    return response

