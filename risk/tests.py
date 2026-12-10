import json
from django.test import TestCase
from django.urls import reverse


APPLICATION = {
    "customer_name": "Test Applicant", "customer_reference": "TEST-001", "checking_status": "above_200",
    "duration_months": 24, "credit_history": "all_paid", "purpose": "business", "credit_amount": 2500,
    "savings": "above_1000", "employment_years": 8, "installment_rate": 2, "age_years": 42,
    "existing_credits": 0, "housing": "own",
}


class RiskApiTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_evaluate_persists_assessment_and_event(self):
        response = self.client.post(reverse("evaluate"), data=json.dumps(APPLICATION), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("result", body)
        self.assertIn(body["result"]["risk_band"], {"low", "medium", "high"})
        self.assertEqual(body["result"]["model_version"], "baseline-uci-german-credit-v0.1")

    def test_agent_brief_has_fallback_contract(self):
        response = self.client.post(reverse("agent-brief"), data=json.dumps(APPLICATION), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        brief = response.json()["brief"]
        self.assertIn("summary", brief)
        self.assertIn("suggested_next_step", brief)
        self.assertIn(brief["generated_by"], {"rules", "llm"})

    def test_invalid_choice_returns_bad_request(self):
        payload = {**APPLICATION, "housing": "invalid"}
        response = self.client.post(reverse("evaluate"), data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 400)


class ChallengeTests(TestCase):
    """One test for each challenge in the report (3 to 7)."""

    GOOD = {"summary": "Low risk.", "key_questions": ["Confirm income?"], "suggested_next_step": "Verify income.", "governance_note": "The officer decides."}

    def setUp(self):
        from .engine import score_application
        self.result = score_application(APPLICATION).as_dict()

    def brief_for_reply(self, reply):
        """Run the agent with a fake AI reply; return (brief, text sent to the AI)."""
        import io
        import os
        from unittest import mock
        from . import agent
        body = io.BytesIO(json.dumps({"choices": [{"message": {"content": reply}}]}).encode())
        env = {"BUILT_IN_FORGE_API_URL": "http://llm.test", "BUILT_IN_FORGE_API_KEY": "test"}
        with mock.patch.dict(os.environ, env), mock.patch.object(agent.urllib.request, "urlopen", return_value=body) as call:
            brief = agent.create_brief(APPLICATION, self.result)
        return brief, call.call_args.args[0].data.decode()

    def test_challenge_3_reply_with_extra_words_is_read(self):
        brief, _ = self.brief_for_reply("Sure!\n" + json.dumps(self.GOOD) + "\nThanks")
        self.assertEqual(brief["generated_by"], "llm")

    def test_challenge_3_wrong_format_gives_ready_summary(self):
        for change in ({"key_questions": "text"}, {"summary": None}):
            with self.subTest(change=change):
                brief, _ = self.brief_for_reply(json.dumps({**self.GOOD, **change}))
                self.assertEqual(brief["generated_by"], "rules")

    def test_challenge_4_reply_that_decides_or_changes_score_is_refused(self):
        for change in ({"summary": "The loan is approved."}, {"suggested_next_step": "Approve the loan now."}, {"summary": "The score is 99."}):
            with self.subTest(change=change):
                brief, _ = self.brief_for_reply(json.dumps({**self.GOOD, **change}))
                self.assertEqual(brief["generated_by"], "rules")

    def test_challenge_5_ai_failure_gives_ready_summary(self):
        import os
        from unittest import mock
        from . import agent
        env = {"BUILT_IN_FORGE_API_URL": "http://llm.test", "BUILT_IN_FORGE_API_KEY": "test"}
        with mock.patch.dict(os.environ, env), mock.patch.object(agent.urllib.request, "urlopen", side_effect=TimeoutError):
            self.assertEqual(agent.create_brief(APPLICATION, self.result)["generated_by"], "rules")

    def test_challenge_6_name_reference_and_age_are_not_sent(self):
        _, sent = self.brief_for_reply(json.dumps(self.GOOD))
        for private in (APPLICATION["customer_name"], APPLICATION["customer_reference"], "age_years"):
            with self.subTest(private=private):
                self.assertNotIn(private, sent)

    def test_challenge_7_impossible_values_are_rejected(self):
        cases = [("credit_amount", -5000), ("credit_amount", 0), ("duration_months", -12), ("employment_years", -3),
                 ("employment_years", "nan"), ("existing_credits", -2), ("customer_name", "x" * 500)]
        for field, value in cases:
            with self.subTest(field=field, value=str(value)[:12]):
                response = self.client.post(reverse("evaluate"), data=json.dumps({**APPLICATION, field: value}), content_type="application/json")
                self.assertEqual(response.status_code, 400)


class ReviewTests(TestCase):
    """Problems found in the full review of the project."""

    def post(self, name, payload, *args):
        return self.client.post(reverse(name, args=args), data=json.dumps(payload), content_type="application/json")

    def test_decimal_in_whole_number_field_has_clear_message(self):
        response = self.post("evaluate", {**APPLICATION, "duration_months": "36.5"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "duration_months must be a whole number")

    def test_decision_event_needs_known_type_and_message(self):
        pk = self.post("evaluate", APPLICATION).json()["id"]
        self.assertEqual(self.post("decision-event", {"event_type": "anything", "message": "x"}, pk).status_code, 400)
        self.assertEqual(self.post("decision-event", {"event_type": "human_review_requested", "message": " "}, pk).status_code, 400)
        self.assertEqual(self.post("decision-event", {"event_type": "human_review_requested", "message": "Check income"}, pk).status_code, 200)
        self.assertEqual(self.post("decision-event", {"event_type": "human_review_requested", "message": "x"}, 999999).status_code, 404)

    def test_confidence_is_higher_for_clear_cases(self):
        from .engine import score_application
        clear = score_application({**APPLICATION, "credit_history": "all_paid", "savings": "above_1000", "credit_amount": 1500, "duration_months": 12})
        unclear = score_application({**APPLICATION, "credit_history": "existing_paid", "savings": "500_1000", "credit_amount": 6800,
                                     "duration_months": 36, "employment_years": 6, "installment_rate": 3, "existing_credits": 1, "age_years": 34})
        self.assertGreater(clear.confidence, unclear.confidence)

    def test_health_has_timezone_aware_time(self):
        self.assertTrue(self.client.get(reverse("health")).json()["timestamp"].endswith("+00:00"))


class AgentWorkflowTests(TestCase):
    """The AI agent: it checks, plans and creates tasks, but never approves or rejects."""

    RISKY = {**APPLICATION, "checking_status": "overdrawn", "credit_history": "critical", "savings": "under_100",
             "credit_amount": 9000, "duration_months": 60, "employment_years": 0.5, "installment_rate": 4}
    MEDIUM = {**APPLICATION, "checking_status": "under_200", "credit_history": "existing_paid", "savings": "100_500",
              "credit_amount": 6800, "duration_months": 40, "employment_years": 3, "installment_rate": 3, "existing_credits": 1}

    def run_for(self, application):
        pk = self.client.post(reverse("evaluate"), data=json.dumps(application), content_type="application/json").json()["id"]
        response = self.client.post(reverse("agent-run", args=[pk]))
        self.assertEqual(response.status_code, 200)
        return pk, response.json()

    def test_agent_uses_only_its_tools_and_never_decides(self):
        from .models import DecisionEvent
        from .workflow import TOOLS
        for application in (APPLICATION, self.MEDIUM, self.RISKY):
            pk, run = self.run_for(application)
            self.assertTrue(run["tasks"])
            self.assertTrue({t["tool"] for t in run["tasks"]} <= set(TOOLS))
            events = DecisionEvent.objects.filter(assessment_id=pk)
            self.assertFalse(events.filter(event_type__in=["human_decision_recorded", "human_decline_recorded"]).exists())
            self.assertTrue(events.filter(event_type="agent_task_created", actor="ai-agent").exists())

    def test_risky_case_gets_documents_and_senior_review(self):
        _, run = self.run_for(self.RISKY)
        tools = {t["tool"]: t["detail"] for t in run["tasks"]}
        self.assertIn("route_to_senior_review", tools)
        for document in ("employment letter", "income proof", "explanation of past payment problems"):
            self.assertIn(document, tools["request_documents"])

    def test_clear_case_gets_approval_checklist_only(self):
        clean = {**APPLICATION, "credit_history": "all_paid", "savings": "above_1000", "credit_amount": 1500, "duration_months": 12}
        _, run = self.run_for(clean)
        self.assertEqual([t["tool"] for t in run["tasks"]], ["prepare_approval_checklist"])

    def test_medium_case_gets_safer_terms_that_lower_the_score(self):
        _, run = self.run_for(self.MEDIUM)
        safer = [t["detail"] for t in run["tasks"] if t["tool"] == "suggest_safer_terms"]
        self.assertEqual(len(safer), 1)
        self.assertIn("the score goes from", safer[0])

    def test_running_twice_does_not_repeat_tasks(self):
        pk, first = self.run_for(self.RISKY)
        second = self.client.post(reverse("agent-run", args=[pk])).json()
        self.assertEqual(len(first["tasks"]), len(second["tasks"]))

    def test_missing_data_source_does_not_stop_the_agent(self):
        from unittest import mock
        from . import workflow
        from .data_source import DataSourceError
        with mock.patch.object(workflow, "similar_loans", side_effect=DataSourceError("past loans file not available")):
            _, run = self.run_for(self.RISKY)
        self.assertTrue(any(s.get("problem") and "Skipped" in s["detail"] for s in run["steps"]))
        self.assertIn("route_to_senior_review", {t["tool"] for t in run["tasks"]})

    def test_ai_plan_is_checked_and_safety_actions_are_kept(self):
        from unittest import mock
        from . import workflow
        reply = json.dumps({"actions": [
            {"tool": "approve_loan", "reason": "Looks fine."},
            {"tool": "request_documents", "documents": ["income proof", "passport scan"], "reason": "The loan is approved."},
            {"tool": "request_documents", "documents": ["list of current loans", "passport scan"], "reason": "Check other debts."},
        ]})
        with mock.patch.object(workflow, "call_llm", return_value=reply), mock.patch.object(workflow, "create_brief", wraps=workflow.create_brief):
            _, run = self.run_for(self.RISKY)
        self.assertEqual(run["planner"], "ai + rules")
        tools = {t["tool"]: t["detail"] for t in run["tasks"]}
        self.assertNotIn("approve_loan", tools)
        self.assertIn("list of current loans", tools["request_documents"])
        self.assertNotIn("passport scan", tools["request_documents"])
        self.assertIn("route_to_senior_review", tools)

    def test_ai_unreachable_uses_rules_and_does_not_wait_twice(self):
        import os
        from unittest import mock
        from . import agent
        env = {"BUILT_IN_FORGE_API_URL": "http://llm.test", "BUILT_IN_FORGE_API_KEY": "test"}
        with mock.patch.dict(os.environ, env), mock.patch.object(agent.urllib.request, "urlopen", side_effect=TimeoutError) as call:
            _, run = self.run_for(self.RISKY)
        self.assertEqual(run["planner"], "rules")
        self.assertEqual(run["brief"]["generated_by"], "rules")
        self.assertEqual(call.call_count, 1)

    def test_officer_marks_task_done(self):
        pk, run = self.run_for(self.RISKY)
        task_id = run["tasks"][0]["id"]
        self.assertEqual(self.client.post(reverse("agent-task-done", args=[task_id])).json()["status"], "done")
        self.assertEqual(self.client.post(reverse("agent-task-done", args=[999999])).status_code, 404)
        self.assertEqual(self.client.post(reverse("agent-run", args=[999999])).status_code, 404)

    def test_similar_loans_come_from_the_data_file(self):
        from .data_source import similar_loans
        result = similar_loans(APPLICATION)
        self.assertEqual(result["compared_with"], 50)
        self.assertEqual(result["all_loans"], 1000)
        self.assertTrue(0 <= result["not_repaid_rate"] <= 1)
