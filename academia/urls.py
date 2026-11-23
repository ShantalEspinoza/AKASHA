from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("importar/", views.upload, name="upload"),
    path("asignaturas/<int:pk>/", views.course_detail, name="course_detail"),
    path("versiones/<int:pk>/", views.version_detail, name="version_detail"),
    path("versiones/<int:pk>/editar/", views.edit_version, name="edit_version"),
    path("versiones/<int:pk>/presentar/", views.submit, name="submit_version"),
    path("versiones/<int:pk>/reutilizar/", views.reuse, name="reuse_version"),
    path("versiones/<int:pk>/exportar/", views.export, name="export_version"),
    path("versiones/<int:pk>/revisar/", views.review, name="review_version"),
]
