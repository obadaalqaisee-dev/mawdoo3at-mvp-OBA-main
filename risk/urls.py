from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login", LoginView.as_view(template_name="risk/login.html", redirect_authenticated_user=True), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
    path("api/health", views.health, name="health"),
    path("api/assessments/recent", views.recent_assessments, name="recent-assessments"),
    path("api/assessments/evaluate", views.evaluate, name="evaluate"),
    path("api/assessments/<int:assessment_id>", views.assessment_detail, name="assessment-detail"),
    path("api/assessments/<int:assessment_id>/events", views.decision_event, name="decision-event"),
    path("api/agent/run/<int:assessment_id>", views.agent_run, name="agent-run"),
    path("api/agent/tasks/<int:task_id>/done", views.agent_task_done, name="agent-task-done"),
]
