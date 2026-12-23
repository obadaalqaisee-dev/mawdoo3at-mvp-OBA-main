from django.db import models


class Assessment(models.Model):
    RISK_BANDS = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
    DECISIONS = [("approve", "Approve"), ("review", "Review"), ("decline", "Decline")]
    OFFICER_DECISIONS = [("approved", "Approved"), ("declined", "Declined")]

    customer_name = models.CharField(max_length=120)
    customer_reference = models.CharField(max_length=80)
    application = models.JSONField()
    risk_score = models.PositiveSmallIntegerField()
    probability_of_default = models.FloatField()
    risk_band = models.CharField(max_length=12, choices=RISK_BANDS)
    decision = models.CharField(max_length=12, choices=DECISIONS)
    model_version = models.CharField(max_length=80)
    result = models.JSONField(default=dict)  # the full score output, as the officer saw it
    officer_decision = models.CharField(max_length=12, choices=OFFICER_DECISIONS, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class DecisionEvent(models.Model):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=60)
    message = models.TextField()
    actor = models.CharField(max_length=120, default="credit-officer")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AgentRun(models.Model):
    """One run of the AI agent on an assessment: its steps, the similar past loans and the summary."""
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="agent_runs")
    planner = models.CharField(max_length=20)
    steps = models.JSONField(default=list)
    similar = models.JSONField(default=dict)
    brief = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AgentTask(models.Model):
    """A task the agent created for the loan officer. The agent never approves or rejects."""
    STATUSES = [("open", "Open"), ("done", "Done")]

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="agent_tasks")
    run = models.ForeignKey(AgentRun, on_delete=models.CASCADE, related_name="tasks")
    tool = models.CharField(max_length=40)
    detail = models.TextField()
    reason = models.TextField(blank=True)
    message = models.JSONField(default=dict)  # the same texts in a form that can be shown in Arabic or English
    status = models.CharField(max_length=10, choices=STATUSES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)
    done_at = models.DateTimeField(null=True, blank=True)
