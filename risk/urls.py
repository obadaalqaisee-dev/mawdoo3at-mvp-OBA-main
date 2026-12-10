from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/health", views.health, name="health"),
    path("api/assessments/recent", views.recent_assessments, name="recent-assessments"),
    path("api/assessments/evaluate", views.evaluate, name="evaluate"),
    path("api/agent/brief", views.agent_brief, name="agent-brief"),
    path("api/assessments/<int:assessment_id>/events", views.decision_event, name="decision-event"),
    path("api/agent/run/<int:assessment_id>", views.agent_run, name="agent-run"),
    path("api/agent/tasks/<int:task_id>/done", views.agent_task_done, name="agent-task-done"),
]
