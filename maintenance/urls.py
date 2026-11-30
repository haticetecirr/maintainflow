from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("ekipman/", views.equipment_list, name="equipment_list"),
    path("ekipman/yeni/", views.equipment_form, name="equipment_create"),
    path("ekipman/<int:pk>/", views.equipment_detail, name="equipment_detail"),
    path("ekipman/<int:pk>/duzenle/", views.equipment_form, name="equipment_edit"),
    path("is-emirleri/", views.workorder_list, name="workorder_list"),
    path("ariza-bildir/", views.report_fault, name="report_fault"),
    path("is-emirleri/<int:pk>/", views.workorder_detail, name="workorder_detail"),
    path("is-emirleri/<int:pk>/ata/", views.workorder_assign, name="workorder_assign"),
    path("is-emirleri/<int:pk>/oncelik/", views.workorder_priority, name="workorder_priority"),
    path("is-emirleri/<int:pk>/kapat/", views.workorder_close, name="workorder_close"),
    path("is-emirleri/<int:pk>/yeniden-ac/", views.workorder_reopen, name="workorder_reopen"),
    path("is-emirleri/<int:pk>/basla/", views.workorder_start, name="workorder_start"),
    path("is-emirleri/<int:pk>/rapor/", views.workorder_report, name="workorder_report"),
    path("is-emirleri/<int:pk>/parca/", views.workorder_add_part, name="workorder_add_part"),
    path("bildirimler/", views.notifications, name="notifications"),
]
