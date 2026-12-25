# Limitations and next steps

## Fixed since the Phase 4 report

| Phase 4 limitation | Now |
|---|---|
| Age was part of the score | Age is removed from the form, the API and the score |
| The points were written by hand | The points are learned from the data and tested on unseen loans |
| No login | Every page needs a login, and decisions keep the username |
| Not tested with the live AI model | Tested live (see below) |
| English only | Arabic (right to left) and English |
| Sample numbers on the overview page | All numbers come from the database |

## Limitations

- **Data:** 1,000 German loans from 1973–1975, with too many bad loans compared with a normal bank. For learning only.
- **Test of the score:** the groups were chosen after looking at the same data, so the quality on new loans may be a little lower.
- **Left out of the score:** housing, installment share and number of loans. In this old data, a higher installment share goes with *fewer* unpaid loans, which does not make sense for a bank rule. The agent still uses them in its checks and comparison.
- **Fairness:** age, sex and nationality are not used, but a full fairness test was not done.
- **AI model:** tested live with `python manage.py test_ai` (3 cases, English and Arabic). 23 December 2026: 10 of 12 answers were accepted in the first run and 12 of 12 in a later run. 25 December 2026: 11 of 12, then 12 of 12 with the final code. The rules replace a refused answer. This is a small test. The automatic tests use simulated replies.
- **Free Groq plan:** our key allowed 100 requests a day, which is about 50 assessments. After that the agent works with rules.
- **Checks on AI text:** they look for known English and Arabic phrases, and a word list cannot cover every sentence. On 25 December 2026 we wrote 12 new sentences that decide without the usual words, and all 12 passed the check. These phrases were added, but other unusual wording can still pass. The real score is always shown next to the text.
- **Language:** text written by the AI model stays in the language it was written in. Everything else changes with the language button.
- **Waiting time:** each run asks the model twice, and each request waits up to 12 seconds.
- **Accounts:** all officers have the same rights, there is no limit on wrong passwords, and the database owner can still change the log.

## Next steps

1. Get real, anonymous data from a lender.
2. Do a fairness test and a legal review.
3. Add a senior-reviewer role.
4. Let the agent read uploaded documents.
