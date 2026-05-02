from django.urls import path, re_path
from . import views
from .views import SearchResultsView

app_name = 'catalog'
urlpatterns = [
    path('p/asset/', views.DevicePublicScanView.as_view(), name='device-public-scan'),
    path('', views.index, name='index1'),
    path('search/', SearchResultsView.as_view(), name='search_result'),
    re_path(r"^inventorys/labels/$", views.InventoryLabelsListView.as_view(), name="inventory_labels"),
    re_path(r"^inventorys/$", views.InventoryListView.as_view(), name="inventory"),
    re_path(r"^devices/$", views.DeviceListView.as_view(), name="devices"),
    re_path(
        r"^devices/export/xlsx/$",
        views.DeviceExportView.as_view(),
        name="devices-export",
    ),
    re_path(
        r"^devices/import/template/$",
        views.DeviceImportTemplateView.as_view(),
        name="devices-import-template",
    ),
    re_path(
        r"^devices/import/$",
        views.DeviceImportView.as_view(),
        name="devices-import",
    ),
    re_path(r"^device/(?P<pk>\d+)/edit/$", views.DeviceUpdateView.as_view(), name="device-edit"),
    re_path(r"^device/(?P<pk>\d+)/scan/$", views.DeviceScanView.as_view(), name="device-scan"),
    re_path(r"^device/(?P<pk>\d+)$", views.DeviceDetailView.as_view(), name="device-detail"),
    re_path(r"^customers/$", views.CustomerListView.as_view(), name="customers"),
    re_path(
        r"^customer/(?P<pk>\d+)$",
        views.CustomerDetailView.as_view(),
        name="customer_detail",
    ),
    re_path(r"^trackers/$", views.TrackerListView.as_view(), name="trackers"),
    re_path(
        r"^tracker/(?P<pk>\d+)$",
        views.TrackerDetailView.as_view(),
        name="tracker_detail",
    ),

]