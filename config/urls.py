from django.contrib import admin
from django.urls import path
from atendimento.views import webhook

urlpatterns = [path("admin/", admin.site.urls), path("webhook/", webhook)]

