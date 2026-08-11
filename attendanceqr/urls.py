from django.urls import path
from . import views

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('scan/', views.scan_check, name='scan_check'),
    path('save-peserta/', views.save_peserta, name='save_peserta'),
    path("resit/<int:kehadiran_id>/", views.resit_view, name="resit_view"),
    path('delete_event_upload/<int:event_id>/', views.delete_event_upload, name='delete_event_upload'),
    path("event/<int:event_id>/edit/", views.edit_event, name="edit_event"),
    path("events/", views.event_list, name="event_list"),
    path('peserta/', views.peserta_list, name='peserta_list'),
    path("peserta/<int:pk>/edit/", views.edit_peserta, name="edit_peserta"),
    path("peserta/<int:pk>/delete/", views.delete_peserta, name="delete_peserta"),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('report/', views.report, name='report'),
    path('export/', views.export_excel, name='export_excel'),
    
    

    path("export/<int:event_id>/", views.export_peserta_excel, name="export_peserta_excel"),
    
]

# Tambah ini untuk serve media semasa DEBUG=True
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
