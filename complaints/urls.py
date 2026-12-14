from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_complaint, name='submit_complaint'),
    path('my-complaints/', views.my_complaints, name='my_complaints'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('export-excel/', views.export_excel, name='export_excel'),
    path('survey/', views.survey, name='survey'),
    path('export-survey/', views.export_survey, name='export_survey'),
]
