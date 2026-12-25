"""All Arabic texts in one place. The key is the English text, so a missing translation shows in English."""
from __future__ import annotations

from django.utils.translation import get_language

AR = {
    # login and page frame
    "Log in": "تسجيل الدخول", "Log out": "تسجيل الخروج", "Username": "اسم المستخدم", "Password": "كلمة المرور",
    "Wrong username or password.": "اسم المستخدم أو كلمة المرور غير صحيحة.",
    "Please log in again.": "يرجى تسجيل الدخول مرة أخرى.",
    "credit intelligence": "تقييم مخاطر القروض", "Loan officer": "موظف القروض",
    "Overview": "نظرة عامة", "New assessment": "تقييم جديد", "Assessments": "التقييمات", "About the model": "عن النموذج",
    "Demo version": "نسخة تجريبية",
    "Student project. Not for real lending decisions.": "مشروع طلابي، وليس لقرارات إقراض حقيقية.",
    # overview
    "Assess a loan with clear reasons.": "قيّم القرض بأسباب واضحة.",
    "Enter an application. You get a risk score, the reasons behind it, and tasks from the AI agent. The decision stays with you.":
        "أدخل بيانات الطلب لتحصل على درجة الخطورة وأسبابها ومهام من الوكيل الذكي. القرار يبقى لك.",
    "Average score": "متوسط الدرجة", "Waiting for a decision": "بانتظار القرار", "Risk levels": "مستويات الخطورة",
    "All saved assessments": "كل التقييمات المحفوظة", "Recent assessments": "آخر التقييمات", "Click one to open it.": "اضغط على أي تقييم لفتحه.",
    "No assessments yet.": "لا توجد تقييمات بعد.", "View all": "عرض الكل",
    # form
    "Application": "بيانات الطلب", "Applicant name": "اسم مقدم الطلب", "Application reference": "رقم الطلب",
    "Used by the score": "تدخل في حساب الدرجة",
    "Used by the agent only": "يستخدمها الوكيل فقط",
    "The agent uses these for its checks and to find similar past loans. They do not change the score.":
        "يستخدمها الوكيل للفحص وللبحث عن قروض سابقة مشابهة، ولا تغيّر الدرجة.",
    "Checking account": "الحساب الجاري", "Balance of 200 or more, or salary account": "رصيد 200 أو أكثر، أو حساب راتب", "Balance below 200": "رصيد أقل من 200",
    "Overdrawn": "رصيد سالب", "No account": "لا يوجد حساب",
    "Credit history": "السجل الائتماني", "Current loans are paid on time": "القروض الحالية تُسدَّد في موعدها", "All loans at this bank were repaid": "سُدّدت كل القروض في هذا البنك",
    "Late payments in the past": "تأخر سابق في السداد", "Problem account or loans at other banks": "حساب متعثر أو قروض في بنوك أخرى", "No loans before": "لا توجد قروض سابقة",
    "Savings": "المدخرات", "Under 100": "أقل من 100", "Unknown or none": "غير معروفة أو لا توجد",
    "1,000 or more": "1,000 أو أكثر", "Requested amount": "المبلغ المطلوب", "Duration in months": "المدة بالأشهر", "Years in current job": "سنوات العمل الحالي",
    "Purpose": "الغرض", "Business": "عمل تجاري", "Car": "سيارة", "Home repairs": "إصلاح المنزل", "Education": "تعليم", "Household goods": "مستلزمات منزلية", "Other": "غير ذلك",
    "Installment share of income": "نسبة القسط من الدخل", "Under 20%": "أقل من 20%", "35% or more": "35% أو أكثر",
    "Current loans": "القروض الحالية", "Housing": "السكن", "Own": "ملك", "Rent": "إيجار", "Free": "مجاني",
    "Calculate risk": "احسب الخطورة", "Calculating…": "جارٍ الحساب…",
    "The result will appear here.": "ستظهر النتيجة هنا.",
    "Fill in the application and press Calculate risk.": "املأ بيانات الطلب ثم اضغط «احسب الخطورة».",
    "Could not calculate": "تعذّر الحساب",
    # input errors
    "The application data is not valid.": "بيانات الطلب غير صالحة.", "{field} is required.": "الحقل «{field}» مطلوب.",
    "{field} must be a number.": "الحقل «{field}» يجب أن يكون رقماً.", "{field} must be a whole number.": "الحقل «{field}» يجب أن يكون رقماً صحيحاً.",
    "{field} must be between {low} and {high}.": "الحقل «{field}» يجب أن يكون بين {low} و{high}.",
    "{field} is not valid.": "قيمة الحقل «{field}» غير صالحة.", "{field} is too long.": "الحقل «{field}» أطول من المسموح.",
    "Assessment not found.": "التقييم غير موجود.", "Task not found.": "المهمة غير موجودة.", "Unknown decision.": "قرار غير معروف.",
    "This application already has a final decision.": "لهذا الطلب قرار نهائي مسجّل.",
    "The request failed.": "فشل الطلب.",
    # result
    "low": "منخفضة", "medium": "متوسطة", "high": "عالية",
    "low risk": "خطورة منخفضة", "medium risk": "خطورة متوسطة", "high risk": "خطورة عالية",
    "of 100 similar customers do not repay (estimate)": "من كل 100 عميل مشابه لا يسددون (تقدير)",
    "Why this score?": "لماذا هذه الدرجة؟", "Plus raises the risk, minus lowers it.": "الموجب يرفع الخطورة والسالب يخفضها.",
    "This assessment was made with an older model, so the reasons are not available.": "أُجري هذا التقييم بنموذج أقدم، لذلك لا تتوفر الأسباب.",
    "Loan duration": "مدة القرض", "Employment": "العمل", "No clear effect.": "لا يوجد أثر واضح.",
    "Close to the average customer: only a small effect.": "قريب من متوسط العملاء: أثره بسيط.",
    "Customers with this account status missed payments more often.": "العملاء بهذه الحالة للحساب تعثروا أكثر.",
    "Customers with this account status repaid more often.": "العملاء بهذه الحالة للحساب سددوا أكثر.",
    "This repayment history is linked to more missed payments.": "هذا السجل يرتبط بتعثر أكثر.",
    "This repayment history is linked to fewer missed payments.": "هذا السجل يرتبط بتعثر أقل.",
    "Savings are low or unknown.": "المدخرات قليلة أو غير معروفة.", "Savings can cover a difficult period.": "المدخرات تكفي لتغطية فترة صعبة.",
    "A longer loan has more time for problems.": "القرض الأطول فيه وقت أكثر لحدوث مشاكل.", "A short loan has less time for problems.": "القرض القصير فيه وقت أقل لحدوث مشاكل.",
    "The amount is large.": "المبلغ كبير.", "The amount is not large.": "المبلغ ليس كبيراً.",
    "The customer started this job a short time ago.": "بدأ العميل عمله الحالي منذ فترة قصيرة.", "The customer has a stable job.": "عمل العميل مستقر.",
    # agent
    "AI agent": "الوكيل الذكي", "The agent is checking the application…": "الوكيل يفحص الطلب…", "The agent could not finish.": "لم يتمكن الوكيل من الإكمال.",
    "Run the agent": "شغّل الوكيل", "rules": "قواعد", "ai + rules": "ذكاء اصطناعي + قواعد", "llm": "ذكاء اصطناعي",
    "Tasks for the officer": "مهام الموظف", "No tasks.": "لا توجد مهام.", "Done": "تمت", "Mark done": "إنهاء",
    "How the agent worked": "كيف عمل الوكيل", "Summary": "الملخص", "Next step": "الخطوة التالية",
    "Read the application": "قراءة الطلب", "The score is {score} of 100 ({band}).": "الدرجة {score} من 100 ({band}).",
    "Compared with past loans": "المقارنة مع قروض سابقة", "{bad} of {all} similar past loans were not repaid.": "{bad} من {all} قرضاً سابقاً مشابهاً لم تُسدَّد.",
    "Skipped: {why}": "تم التخطي: {why}", "The past loans file is not available.": "ملف القروض السابقة غير متاح.", "The past loans file is empty.": "ملف القروض السابقة فارغ.",
    "Checked the application": "فحص الطلب", "Points that need attention: {count}.": "نقاط تحتاج إلى انتباه: {count}.",
    "Planned the next steps": "تخطيط الخطوات التالية", "Planned by the AI model and checked by rules.": "خطّط لها نموذج الذكاء الاصطناعي وراجعتها القواعد.", "Planned by rules.": "خُطّطت بالقواعد.",
    "A tool failed": "فشلت إحدى الأدوات", "The other steps continued.": "استمرت باقي الخطوات.",
    "Tried safer terms": "تجربة شروط أكثر أماناً", "The score did not go down, so there is no suggestion.": "لم تنخفض الدرجة، لذلك لا يوجد اقتراح.",
    "Created the tasks": "إنشاء المهام", "New tasks for the officer: {count}.": "مهام جديدة للموظف: {count}.",
    "Wrote the summary": "كتابة الملخص", "Written by the AI model.": "كتبه نموذج الذكاء الاصطناعي.", "Written by rules.": "كُتب بالقواعد.",
    "The customer has worked less than one year.": "العميل يعمل منذ أقل من سنة.", "The monthly payment is a large part of the income.": "القسط الشهري جزء كبير من الدخل.",
    "Savings are low or unknown for a large loan.": "المدخرات قليلة أو غير معروفة مقارنة بحجم القرض.", "The customer had payment problems before.": "واجه العميل مشاكل سداد سابقة.",
    "The customer already has three or more loans.": "لدى العميل ثلاثة قروض أو أكثر.", "The risk level is high.": "مستوى الخطورة عالٍ.", "The risk level is medium.": "مستوى الخطورة متوسط.",
    "A smaller loan or a shorter duration may lower the risk.": "مبلغ أقل أو مدة أقصر قد يخفض الخطورة.", "Similar past loans failed more often than the score expects.": "القروض المشابهة تعثرت أكثر مما تتوقعه الدرجة.",
    "No problems were found.": "لم توجد مشاكل.",
    "Ask the customer for: {documents}.": "اطلب من العميل: {documents}.", "income proof": "إثبات دخل", "bank statements for the last 3 months": "كشف حساب لآخر 3 أشهر",
    "employment letter": "شهادة عمل", "explanation of past payment problems": "توضيح مشاكل السداد السابقة", "list of current loans": "قائمة القروض الحالية",
    "Send this case to a senior reviewer before any decision.": "أرسل هذه الحالة إلى مراجع أول قبل أي قرار.",
    "Before you decide: check the ID, confirm the income, and confirm the bank account.": "قبل القرار: تحقق من الهوية وأكّد الدخل والحساب البنكي.",
    "With an amount of {amount} for {duration} months, the score goes from {old} to {new} ({band}).": "بمبلغ {amount} لمدة {duration} شهراً تنخفض الدرجة من {old} إلى {new} ({band}).",
    "This application is {band}: about {score} of 100 similar customers do not repay.": "هذا الطلب ذو {band}: نحو {score} من كل 100 عميل مشابه لا يسددون.",
    "Do the standard checks, then record your decision.": "أجرِ الفحوصات المعتادة ثم سجّل قرارك.", "Check the income and the current loans before you decide.": "تحقق من الدخل والقروض الحالية قبل أن تقرر.",
    "Ask a senior reviewer to check this case before you decide.": "اطلب من مراجع أول فحص هذه الحالة قبل أن تقرر.",
    # decision
    "Your decision": "قرارك", "The agent cannot approve or reject a loan. You decide, and the decision is saved once.": "الوكيل لا يوافق على القرض ولا يرفضه. القرار لك، ويُسجَّل مرة واحدة.",
    "Ask for review": "طلب مراجعة", "Approve": "موافقة", "Decline": "رفض", "Save this final decision?": "هل تريد حفظ هذا القرار النهائي؟",
    "approved": "تمت الموافقة", "declined": "مرفوض", "waiting": "بانتظار القرار",
    "Asked for another review.": "طلب مراجعة أخرى.", "Approved the loan.": "وافق على القرض.", "Declined the loan.": "رفض القرض.",
    "Click an application to open it.": "اضغط على أي طلب لفتحه.", "Search by name or reference": "ابحث بالاسم أو رقم الطلب",
    "Previous": "السابق", "Next": "التالي", "No results.": "لا توجد نتائج.",
    "Applicant": "مقدم الطلب", "Reference": "رقم الطلب", "Risk": "الخطورة", "Score": "الدرجة", "Decision": "القرار", "Date": "التاريخ", "Open": "فتح",
    # about the model
    "How the score works": "كيف تُحسب الدرجة",
    "The points are learned from 1,000 past German loans (1973–1975, UCI).": "النقاط متعلَّمة من 1,000 قرض ألماني سابق (1973–1975، UCI).",
    "The score uses 6 facts. Age, sex and nationality are not used.": "تستخدم الدرجة 6 معلومات. العمر والجنس والجنسية غير مستخدمة.",
    "The name and the reference are never sent to the AI model.": "لا يُرسل الاسم ولا رقم الطلب إلى نموذج الذكاء الاصطناعي.",
    "The AI agent creates tasks only. The officer makes the decision.": "الوكيل ينشئ مهام فقط. الموظف هو من يقرر.",
    "How good is the score?": "ما مدى جودة الدرجة؟",
    "Tested on loans the model did not see (5-fold cross-validation).": "اختُبرت على قروض لم يرها النموذج (تحقق متقاطع بخمسة أجزاء).",
    "Level": "المستوى", "Loans": "القروض", "Expected not repaid": "المتوقع عدم سداده", "Actually not repaid": "ما لم يُسدَّد فعلاً",
    "Ranking quality (AUC, 1 is perfect, 0.5 is guessing)": "جودة الترتيب (AUC: القيمة 1 مثالية و0.5 تخمين)",
    "Limits": "الحدود", "The data is old and from one country. It is for learning and testing only.": "البيانات قديمة ومن بلد واحد، وهي للتعلم والاختبار فقط.",
    "Amounts are in German marks, as in the data.": "المبالغ بالمارك الألماني كما في البيانات.",
    "Before real use, the bank needs its own data, a fairness test and a legal review.": "قبل الاستخدام الحقيقي يحتاج البنك إلى بياناته واختبار عدالة ومراجعة قانونية.",
}


def t(text: str) -> str:
    """The text in the current language."""
    return AR.get(text, text) if (get_language() or "").startswith("ar") else text


# Texts with values are saved as {"text", "args"}, so a saved case can be shown in both languages.
def say(text: str, **args) -> dict:
    return {"text": text, "args": args}


def _render(message, translate, comma: str) -> str:
    if isinstance(message, str):
        return translate(message)
    values = {}
    for key, value in message["args"].items():
        if isinstance(value, list):
            value = comma.join(translate(v) for v in value)
        values[key] = translate(value) if isinstance(value, str) else value
    text = translate(message["text"])
    return text.format(**values) if values else text


def show(message) -> str:
    return _render(message, t, "، " if t("Done") != "Done" else ", ")


def english(message) -> str:
    return _render(message, str, ", ")
