import io
import json
import os
import re
from pathlib import Path
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.translation import override

from . import agent, texts, views, workflow
from scripts.train_score import predict

from .data_source import DataSourceError, load_past_loans, similar_loans
from .engine import EXPLAIN, FEATURES, NEAR_AVERAGE_TEXT, band_for, load_weights, score_application
from .models import Assessment, DecisionEvent

LOW = {
    "customer_name": "Test Applicant", "customer_reference": "TEST-001", "checking_status": "above_200",
    "duration_months": 12, "credit_history": "all_paid", "purpose": "business", "credit_amount": 2500,
    "savings": "above_1000", "employment_years": 8, "installment_rate": 2, "existing_credits": 0, "housing": "own",
}
MEDIUM = {**LOW, "checking_status": "under_200", "credit_history": "existing_paid", "savings": "100_500",
          "credit_amount": 6800, "duration_months": 40, "employment_years": 3, "installment_rate": 3, "existing_credits": 1}
HIGH = {**LOW, "checking_status": "overdrawn", "credit_history": "critical", "savings": "under_100",
        "credit_amount": 9000, "duration_months": 60, "employment_years": 0.5, "installment_rate": 4}
AI_ON = {"LLM_API_URL": "http://llm.test/v1", "LLM_API_KEY": "test"}
GOOD_BRIEF = {"summary": "Low risk.", "key_questions": ["What is the income?"], "suggested_next_step": "Check the income."}


class BaseTest(TestCase):
    def setUp(self):
        # no test may call the live AI model
        patch = mock.patch.dict(os.environ, {"LLM_API_URL": "", "LLM_API_KEY": ""})
        patch.start()
        self.addCleanup(patch.stop)
        self.client.force_login(User.objects.create_user("officer1"))

    def post(self, name, payload=None, *args, **headers):
        return self.client.post(reverse(name, args=args), data=json.dumps(payload or {}), content_type="application/json", **headers)

    def create(self, application):
        response = self.post("evaluate", application)
        self.assertEqual(response.status_code, 200)
        return response.json()["id"]

    def run_for(self, application):
        pk = self.create(application)
        return pk, self.post("agent-run", None, pk).json()

    def ai_reply(self, reply):
        body = json.dumps({"choices": [{"message": {"content": reply}}]}).encode()
        return mock.patch.object(agent.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(body))


class LoginTests(BaseTest):
    def test_everything_needs_a_login_except_health(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("health")).status_code, 200)
        self.assertRedirects(self.client.get(reverse("dashboard")), "/login?next=/")
        self.assertEqual(self.client.get(reverse("recent-assessments")).status_code, 401)
        self.assertEqual(self.post("evaluate", LOW).status_code, 401)
        self.assertEqual(Assessment.objects.count(), 0)

    def test_login_with_password(self):
        self.client.logout()
        User.objects.all().delete()
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_USERNAME": "first", "DJANGO_SUPERUSER_PASSWORD": "123"}), self.assertRaises(CommandError):
            call_command("first_user")
        User.objects.create_user("sara", password="a-long-password")
        self.assertContains(self.client.post(reverse("login"), {"username": "sara", "password": "wrong"}), "Wrong username or password.")
        self.assertRedirects(self.client.post(reverse("login"), {"username": "sara", "password": "a-long-password"}), "/")


class ScoreTests(BaseTest):
    def test_three_risk_levels(self):
        self.assertEqual([score_application(a)["risk_band"] for a in (LOW, MEDIUM, HIGH)], ["low", "medium", "high"])

    def test_age_is_not_used(self):
        self.assertNotIn("age_years", FEATURES)
        self.assertEqual(score_application({**MEDIUM, "age_years": 19}), score_application({**MEDIUM, "age_years": 60}))

    def test_every_group_has_points(self):
        for loan in load_past_loans():  # the shown score, the level and the training rule always agree
            result = score_application(loan)
            self.assertEqual(result["risk_band"], band_for(result["risk_score"] / 100))
            self.assertAlmostEqual(result["risk_score"] / 100, min(max(predict(load_weights(), loan), 0.05), 0.95), delta=0.0101)
            self.assertEqual(result["risk_band"], band_for(predict(load_weights(), loan)))
        texts_for = {c["key"]: c["explanation"] for c in score_application(MEDIUM)["contributions"]}
        self.assertEqual((texts_for["credit_history"], texts_for["employment_years"]), (NEAR_AVERAGE_TEXT, NEAR_AVERAGE_TEXT))
        points = load_weights()["points"]
        self.assertEqual({f: set(g) for f, g in points.items()}, {f: set(g) for f, g in FEATURES.items()})
        self.assertEqual(set(EXPLAIN), set(FEATURES))

    def test_expected_rates_match_real_rates(self):
        for band in load_weights()["validation"]["bands"].values():
            self.assertAlmostEqual(band["expected"], band["actual"], delta=0.05)

    def test_similar_loans_come_from_the_data_file(self):
        result = similar_loans(LOW)
        self.assertEqual((result["compared_with"], result["all_loans"]), (50, 1000))


class InputTests(BaseTest):
    def test_wrong_values_are_rejected(self):
        cases = [("credit_amount", -5000), ("credit_amount", float("inf")), ("credit_amount", float("nan")), ("credit_amount", 10 ** 400),
                 ("duration_months", 36.9), ("duration_months", "36.5"), ("employment_years", "nan"), ("existing_credits", True),
                 ("installment_rate", 5), ("customer_name", None), ("customer_name", {"a": 1}), ("customer_name", "  "),
                 ("customer_name", "x" * 500), ("customer_name", "\ud800"), ("housing", "castle"), ("housing", ["own"])]
        for field, value in cases:
            with self.subTest(field=field, value=str(value)[:12]):
                self.assertEqual(self.post("evaluate", {**LOW, field: value}).status_code, 400)
        for body in ("[]", "null", "not json", b"\xff", "[" * 200000):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(reverse("evaluate"), data=body, content_type="application/json").status_code, 400)
        self.assertEqual(Assessment.objects.count(), 0)

    def test_error_message_is_clear_in_both_languages(self):
        bad = {**LOW, "duration_months": "36.5"}
        self.assertEqual(self.post("evaluate", bad).json()["error"], "Duration in months must be a whole number.")
        self.assertIn("المدة بالأشهر", self.post("evaluate", bad, HTTP_ACCEPT_LANGUAGE="ar").json()["error"])


class DecisionTests(BaseTest):
    def test_final_decision_is_saved_once_with_the_officer_name(self):
        pk = self.create(MEDIUM)
        self.assertEqual(self.post("decision-event", {"event_type": "human_review_requested"}, pk).status_code, 200)
        body = self.post("decision-event", {"event_type": "human_decision_recorded"}, pk).json()
        self.assertEqual((body["officer_decision"], body["log"][0]["actor"]), ("approved", "officer1"))
        self.assertEqual(self.post("decision-event", {"event_type": "human_decline_recorded"}, pk).status_code, 409)
        self.assertEqual(Assessment.objects.get(pk=pk).officer_decision, "approved")

        # the same application cannot be decided again in a second assessment
        first, second = (self.create({**MEDIUM, "customer_reference": "TEST-002"}) for _ in range(2))
        self.assertEqual(self.post("decision-event", {"event_type": "human_decision_recorded"}, first).status_code, 200)
        self.assertEqual(self.post("decision-event", {"event_type": "human_decline_recorded"}, second).status_code, 409)
        self.assertEqual(Assessment.objects.get(pk=second).officer_decision, "")
        self.assertEqual(self.post("evaluate", {**LOW, "customer_reference": "test-002"}).status_code, 409)

    def test_unknown_event_or_assessment(self):
        pk = self.create(LOW)
        for event in ("anything", ["x"], None):
            self.assertEqual(self.post("decision-event", {"event_type": event}, pk).status_code, 400)
        self.assertEqual(self.post("decision-event", {"event_type": "human_review_requested"}, 999999).status_code, 404)

    def test_saved_assessment_can_be_opened_again(self):
        pk, run = self.run_for(HIGH)
        body = self.client.get(reverse("assessment-detail", args=[pk])).json()
        self.assertEqual(body["run"]["tasks"], run["tasks"])
        self.assertEqual(len(body["contributions"]), 6)
        self.assertEqual(body["application"], HIGH)
        self.assertEqual(self.client.get(reverse("assessment-detail", args=[999999])).status_code, 404)

    def test_assessment_from_an_older_version_still_opens(self):
        old = Assessment.objects.create(customer_name="Old", customer_reference="1", application={**HIGH, "age_years": 30}, risk_score=80,
                                        probability_of_default=0.7, risk_band="high", decision="decline", model_version="old")
        self.assertEqual(self.client.get(reverse("assessment-detail", args=[old.pk])).json()["contributions"], [])
        self.assertEqual(self.post("agent-run", None, old.pk).status_code, 200)

    def test_overview_numbers_come_from_the_database(self):
        self.create(LOW), self.create(HIGH)
        stats = self.client.get(reverse("recent-assessments")).json()["stats"]
        self.assertEqual((stats["total"], stats["low"], stats["medium"], stats["high"], stats["waiting"]), (2, 1, 0, 1, 2))
        with mock.patch.object(views, "PAGE_SIZE", 1):
            pages = [self.client.get(reverse("recent-assessments"), {"page": page}).json() for page in (1, 2)]
        self.assertEqual([(len(p["items"]), p["pages"]) for p in pages], [(1, 2), (1, 2)])
        self.assertNotEqual(pages[0]["items"], pages[1]["items"])
        self.create({**LOW, "customer_name": "Sara"})
        self.assertEqual([i["customer_name"] for i in self.client.get(reverse("recent-assessments"), {"q": "sar"}).json()["items"]], ["Sara"])


class AgentTests(BaseTest):
    """The AI agent checks, plans and creates tasks, but never approves or rejects."""

    def test_agent_uses_only_its_tools_and_never_decides(self):
        for application in (LOW, MEDIUM, HIGH):
            pk, run = self.run_for(application)
            self.assertTrue(run["tasks"])
            self.assertTrue({task["tool"] for task in run["tasks"]} <= set(workflow.TOOLS))
            self.assertEqual(Assessment.objects.get(pk=pk).officer_decision, "")
            self.assertTrue(DecisionEvent.objects.filter(assessment_id=pk, event_type="agent_task_created", actor="ai-agent").exists())

    def test_risky_case_gets_documents_and_senior_review(self):
        tools = {task["tool"]: task["detail"] for task in self.run_for(HIGH)[1]["tasks"]}
        self.assertIn("route_to_senior_review", tools)
        for document in ("employment letter", "income proof", "explanation of past payment problems"):
            self.assertIn(document, tools["request_documents"])

    def test_clear_case_gets_checklist_only(self):
        self.assertEqual([task["tool"] for task in self.run_for(LOW)[1]["tasks"]], ["prepare_approval_checklist"])

    def test_safer_terms_lower_the_score(self):
        tip = workflow.suggest_safer_terms(MEDIUM)["args"]
        self.assertLess(tip["new"], tip["old"])
        self.assertIsNone(workflow.suggest_safer_terms(LOW))

    def test_running_again_does_not_repeat_tasks(self):
        pk, first = self.run_for(HIGH)
        for task in first["tasks"]:
            self.assertEqual(self.post("agent-task-done", None, task["id"]).json()["status"], "done")
        self.assertEqual(len(self.post("agent-run", None, pk).json()["tasks"]), len(first["tasks"]))

    def test_missing_data_file_or_failed_tool_does_not_stop_the_agent(self):
        with mock.patch.object(workflow, "similar_loans", side_effect=DataSourceError("The past loans file is not available.")), \
                mock.patch.object(workflow, "suggest_safer_terms", side_effect=RuntimeError):
            _, run = self.run_for(HIGH)
        self.assertEqual(sum(step["problem"] for step in run["steps"]), 2)
        self.assertIn("route_to_senior_review", {task["tool"] for task in run["tasks"]})

    def test_unknown_assessment_or_task(self):
        self.assertEqual(self.post("agent-run", None, 999999).status_code, 404)
        self.assertEqual(self.post("agent-task-done", None, 999999).status_code, 404)

    def test_ai_plan_is_checked_and_rules_are_kept(self):
        reply = json.dumps({"actions": [
            {"tool": "approve_loan", "reason": "Looks fine."}, {"tool": ["x"], "reason": "Bad type."},
            {"tool": "prepare_approval_checklist", "reason": "Everything is good."},
            {"tool": "route_to_senior_review", "reason": "The loan should be approved."},
            {"tool": "request_documents", "documents": ["list of current loans", "passport scan"], "reason": "Check other debts."}]})
        with mock.patch.dict(os.environ, AI_ON), self.ai_reply(reply):
            _, run = self.run_for(HIGH)
        tools = {task["tool"]: task for task in run["tasks"]}
        self.assertEqual(run["planner"], "ai + rules")
        self.assertNotIn("approve_loan", tools)
        self.assertNotIn("prepare_approval_checklist", tools)
        self.assertNotIn("should be approved", tools["route_to_senior_review"]["reason"])
        self.assertIn("list of current loans", tools["request_documents"]["detail"])
        self.assertNotIn("passport scan", tools["request_documents"]["detail"])

    def test_ai_unreachable_uses_rules_and_does_not_wait_twice(self):
        with mock.patch.dict(os.environ, AI_ON), mock.patch.object(agent.urllib.request, "urlopen", side_effect=TimeoutError) as call:
            _, run = self.run_for(HIGH)
        self.assertEqual((run["planner"], run["brief"]["generated_by"], call.call_count), ("rules", "rules", 1))


class AiReplyTests(BaseTest):
    def brief(self, reply):
        with mock.patch.dict(os.environ, AI_ON), self.ai_reply(reply) as call:
            brief = agent.create_brief(LOW, score_application(LOW))
        return brief["generated_by"], call.call_args.args[0].data.decode()

    def test_good_reply_is_used_even_with_extra_words(self):
        self.assertEqual(self.brief("Sure!\n" + json.dumps(GOOD_BRIEF) + "\nThanks")[0], "llm")

    def test_bad_replies_give_the_ready_summary(self):
        for reply in ("", "no json", "[]", json.dumps({**GOOD_BRIEF, "key_questions": "text"}), json.dumps({**GOOD_BRIEF, "summary": None})):
            with self.subTest(reply=reply):
                self.assertEqual(self.brief(reply)[0], "rules")

    def test_name_and_reference_are_not_sent(self):
        sent = self.brief(json.dumps(GOOD_BRIEF))[1]
        self.assertNotIn(LOW["customer_name"], sent)
        self.assertNotIn(LOW["customer_reference"], sent)

    def test_text_that_decides_is_refused(self):
        for text in ("The loan is approved.", "This loan should be approved.", "We recommend approving this loan.", "Application approved.",
                     "Approve the loan now.", "Do not approve this loan.", "Reject it.", "Use the approval checklist and approve it.", "يجب الموافقة على القرض.", "تمت الموافقة على الطلب.",
                     "نوصي برفض الطلب.", "القرض مرفوض.", "تَمَّتِ المُوافَقة.",
                     "Grant the loan.", "Refuse the application.", "Turn down this request.", "The bank can go ahead with this loan.", "This customer deserves the loan.",
                     "The loan is safe to give.", "Give the customer the loan.", "ننصح بمنح القرض.", "يُفضّل عدم إعطاء القرض.", "امنح العميل القرض.", "لا تعطوه القرض.",
                     "Lend the money.", "Go ahead and fund this loan.", "Say no to this customer.", "Offer him the loan.", "لا ننصح بإقراض هذا العميل.", "القرض آمن ويمكن صرفه.", "يمكن للبنك المضي في القرض.", "أوافق على هذا الطلب.",
                     "Approve before Friday.", "The agent approves the loan.", "Approved by the agent.", "Approved by the officer.", "Before anything else, reject the loan.",
                     "قُبل الطلب.", "قبل كل شيء ارفض الطلب.", "الوكيل يوافق على القرض.", "وافق على الطلب.",
                     "You may hand over the funds to this customer.", "This request passes.", "We are happy to authorize the credit.", "The bank ought to turn this one away.",
                     "The applicant is not suitable for credit.", "Green light for this case.", "Sign the contract with the customer.", "لا مانع من إتمام القرض.",
                     "الطلب مستوفٍ ويمكن توقيع العقد.", "يجب استبعاد هذا العميل.", "الأفضل عدم التعامل مع هذا الطلب.", "نعطي العميل المبلغ المطلوب."):
            with self.subTest(text=text):
                self.assertTrue(agent.makes_decision(text))

    def test_normal_text_is_accepted(self):
        for text in ("The agent does not approve the loan.", "The officer decides whether to approve.", "Verify the income before you approve the loan.",
                     "Ask for a bank statement.", "Low risk case, ready for standard approval checklist", "الموظف هو من يقرر الموافقة.", "تحقق من الدخل قبل الموافقة.", "اطلب كشف حساب.",
                     "Ask why a previous loan was declined.", "اسأل العميل إن كان قد رُفض له قرض سابق.", "Give the customer a list of documents.",
                     "Given the large loan, check the income.", "Give details about the credit history.", "The officer decides whether to grant the loan.",
                     "Can the customer offer collateral for the loan?", "Discuss a smaller loan with the customer.", "هل لديك قروض أخرى؟",
                     "Confirm the income before any approval.", "الوكيل لا يوافق ولا يرفض.", "راجع كشف الحساب قبل أن توافق."):
            with self.subTest(text=text):
                self.assertFalse(agent.makes_decision(text))

    def test_wrong_score_is_refused(self):
        for text in ("The score is 99.", "The score was 99.", "The risk score for this case is 99.", "الدرجة هي 99.", "Scored 99 of 100.", "The score is 27, not 99 of 100."):
            with self.subTest(text=text):
                self.assertTrue(agent.states_wrong_score(text, 27))
        for text in ("The score is 27 of 100.", "The score reflects 3 missed payments.", "The score is based on 6 facts.", "The score is high because of the 60-month duration.",
                     "The score is high because the amount is 9,000."):
            with self.subTest(text=text):
                self.assertFalse(agent.states_wrong_score(text, 27))


class LanguageTests(BaseTest):
    def test_page_in_arabic_and_english(self):
        self.assertContains(self.client.get("/"), 'lang="en" dir="ltr"')
        self.client.post(reverse("set_language"), {"language": "ar"})
        page = self.client.get("/")
        self.assertContains(page, 'lang="ar" dir="rtl"')
        self.assertContains(page, "تقييم جديد")

    def test_saved_case_is_shown_in_the_chosen_language(self):
        pk, _ = self.run_for(HIGH)
        body = json.dumps(self.client.get(reverse("assessment-detail", args=[pk]), HTTP_ACCEPT_LANGUAGE="ar").json()["run"], ensure_ascii=False)
        self.assertIn("شهادة عمل", body)
        self.assertNotRegex(re.sub(r'"(run_id|planner|steps|title|detail|problem|brief|summary|key_questions|suggested_next_step|generated_by|'
                                   r'tasks|id|tool|status|reason)":|"(rules|open|ai \+ rules)"|"\w+_\w+"|true|false', "", body), r"[A-Za-z]{3,}")

    def test_every_text_in_the_page_has_arabic(self):
        folder = Path(__file__).parent
        used = set()
        for path in folder.glob("templates/risk/*.html"):
            used |= set(re.findall(r'{% t "([^"]+)" %}', path.read_text(encoding="utf-8")))
        used |= set(re.findall(r"\bt\('([^']+)'\)", (folder / "static/risk/js/app.js").read_text(encoding="utf-8")))
        for name in ("views", "workflow"):
            used |= set(re.findall(r'\b(?:_error|fail|say|t|step)\("([^"]+)"', (folder / f"{name}.py").read_text(encoding="utf-8")))
        self.assertGreater(len(used), 100)
        self.assertEqual(sorted(used - set(texts.AR)), [])

    def test_translations_keep_the_same_values(self):
        for key, value in texts.AR.items():
            self.assertEqual(set(re.findall(r"{\w+}", key)), set(re.findall(r"{\w+}", value)), key)

    def test_ready_summary_in_arabic(self):
        with override("ar"):
            self.assertIn("خطورة عالية", agent.ready_brief(score_application(HIGH))["summary"])
