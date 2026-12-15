from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_complaint, name='submit_complaint'),
    path('my-complaints/', views.my_complaints, name='my_complaints'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('export-excel/', views.export_excel, name='export_excel'),
    path('survey/', views.survey, name='survey'),
    path('export-survey/', views.export_survey, name='export_survey'),
    path('complaints/list/', views.complaint_list, name='complaint_list'),

    # مسارات إضافية للواجهات (قراءة فقط)
    path('profile/', views.profile, name='profile'),
    path('notifications/', views.notifications, name='notifications'),
    path('complaint/<int:pk>/', views.complaint_detail, name='complaint_detail'),
    path('reports/', views.reports, name='reports'),
    path('survey-results/', views.survey_results, name='survey_results'),
]
