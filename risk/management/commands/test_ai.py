import logging
import time

from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import override

from risk.agent import LLMUnavailable, call_llm, create_brief
from risk.data_source import similar_loans
from risk.engine import score_application
from risk.workflow import check_application, make_plan

LOW = {"checking_status": "above_200", "duration_months": 12, "credit_history": "all_paid", "purpose": "car", "credit_amount": 2500,
       "savings": "above_1000", "employment_years": 8, "installment_rate": 1, "existing_credits": 0, "housing": "own"}
MEDIUM = {**LOW, "checking_status": "under_200", "duration_months": 40, "credit_history": "existing_paid", "credit_amount": 6800, "employment_years": 3}
HIGH = {**MEDIUM, "checking_status": "overdrawn", "duration_months": 60, "credit_history": "critical", "savings": "under_100",
        "credit_amount": 9000, "employment_years": 0.5, "installment_rate": 4}


class Command(BaseCommand):
    help = "Test the agent with the live AI model: 3 cases in English and Arabic. Saves nothing in the database."

    def handle(self, *args, **options):
        try:
            call_llm([{"role": "user", "content": 'Return this JSON: {"ok": true}'}])
        except LLMUnavailable as error:
            raise CommandError(f"The AI model is not available: {error}. Check LLM_API_URL and LLM_API_KEY in .env.")
        logging.getLogger("risk").setLevel(logging.WARNING)
        good = total = 0
        self.stdout.write("This takes about one minute, because the free Groq plan limits the requests per minute.")
        for language in ("en", "ar"):
            for name, application in (("low", LOW), ("medium", MEDIUM), ("high", HIGH)):
                time.sleep(9)
                with override(language):
                    start = time.monotonic()
                    result, similar = score_application(application), similar_loans(application)
                    _, planner, _ = make_plan(application, result, similar, check_application(application, result, similar))
                    brief = create_brief(application, result)
                total, good = total + 2, good + (planner != "rules") + (brief["generated_by"] == "llm")
                self.stdout.write(f"[{language} / {name}] plan: {planner} | summary: {brief['generated_by']} | {time.monotonic() - start:.1f}s\n  {brief['summary']}")
        self.stdout.write(f"\nAI answers accepted: {good} of {total}. The others were replaced by the rules.")
