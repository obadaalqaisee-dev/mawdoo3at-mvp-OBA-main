import { invokeLLM } from "../_core/llm";
import type { LoanApplication, RiskAssessment } from "../risk/model";

export type CreditAgentBrief = {
  summary: string;
  keyQuestions: string[];
  suggestedNextStep: string;
  governanceNote: string;
  generatedBy: "llm" | "rules";
};

const fallbackBrief = (assessment: RiskAssessment): CreditAgentBrief => ({
  summary: `The application is classified as ${assessment.riskBand} risk with a modeled probability of default of ${(assessment.probabilityOfDefault * 100).toFixed(1)}%. The recommended workflow is ${assessment.decision === "review" ? "manual review" : assessment.decision}.`,
  keyQuestions: assessment.contributions
    .filter(item => item.direction === "risk")
    .slice(0, 3)
    .map(item => item.explanation),
  suggestedNextStep: assessment.recommendedActions[0] ?? "Complete the documented human review workflow.",
  governanceNote: "The agent explains model signals and does not replace a qualified human credit decision-maker.",
  generatedBy: "rules",
});

export async function createCreditAgentBrief(
  input: LoanApplication,
  assessment: RiskAssessment,
): Promise<CreditAgentBrief> {
  const baseline = fallbackBrief(assessment);

  try {
    const response = await invokeLLM({
      model: "gpt-5-mini",
      maxTokens: 650,
      messages: [
        {
          role: "system",
          content:
            "You are a careful credit analyst copilot. Explain the output of a fixed risk model. Never invent facts, never use protected attributes, never make a final lending decision, and never override the numeric score. Return concise JSON with exactly these keys: summary (string), keyQuestions (array of 2-3 strings), suggestedNextStep (string), governanceNote (string).",
        },
        {
          role: "user",
          content: JSON.stringify({
            application: input,
            modelOutput: assessment,
          }),
        },
      ],
    });

    const content = response.choices?.[0]?.message?.content;
    const text = typeof content === "string" ? content : "";
    const jsonText = text.replace(/^```json\s*/i, "").replace(/\s*```$/i, "").trim();
    const parsed = JSON.parse(jsonText) as Partial<CreditAgentBrief>;
    if (
      typeof parsed.summary !== "string" ||
      !Array.isArray(parsed.keyQuestions) ||
      typeof parsed.suggestedNextStep !== "string" ||
      typeof parsed.governanceNote !== "string"
    ) {
      return baseline;
    }

    return {
      summary: parsed.summary,
      keyQuestions: parsed.keyQuestions.filter((item): item is string => typeof item === "string").slice(0, 3),
      suggestedNextStep: parsed.suggestedNextStep,
      governanceNote: parsed.governanceNote,
      generatedBy: "llm",
    };
  } catch (error) {
    console.warn("[CreditAgent] LLM unavailable; using deterministic explanation", error);
    return baseline;
  }
}
