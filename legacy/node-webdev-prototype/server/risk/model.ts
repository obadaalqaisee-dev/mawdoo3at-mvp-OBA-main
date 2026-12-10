import { z } from "zod";

export const loanApplicationSchema = z.object({
  customerName: z.string().trim().min(2).max(120),
  customerReference: z.string().trim().min(3).max(80),
  checkingStatus: z.enum(["overdrawn", "under_200", "above_200", "no_account"]),
  durationMonths: z.number().int().min(3).max(120),
  creditHistory: z.enum(["critical", "delay", "existing_paid", "all_paid", "none"]),
  purpose: z.enum(["car", "home", "education", "business", "household", "other"]),
  creditAmount: z.number().int().min(100).max(100000),
  savings: z.enum(["under_100", "100_500", "500_1000", "above_1000", "unknown"]),
  employmentYears: z.number().min(0).max(60),
  installmentRate: z.number().int().min(1).max(5),
  ageYears: z.number().int().min(18).max(100),
  existingCredits: z.number().int().min(0).max(10),
  housing: z.enum(["rent", "own", "free"]),
});

export type LoanApplication = z.infer<typeof loanApplicationSchema>;

export type RiskContribution = {
  key: string;
  label: string;
  value: number;
  direction: "risk" | "protective";
  explanation: string;
};

export type RiskAssessment = {
  riskScore: number;
  probabilityOfDefault: number;
  riskBand: "low" | "medium" | "high";
  decision: "approve" | "review" | "decline";
  confidence: number;
  modelVersion: string;
  contributions: RiskContribution[];
  recommendedActions: string[];
  disclaimer: string;
};

const clamp = (value: number, min: number, max: number) =>
  Math.min(Math.max(value, min), max);

const contribution = (
  key: string,
  label: string,
  value: number,
  explanation: string,
): RiskContribution => ({
  key,
  label,
  value,
  direction: value >= 0 ? "risk" : "protective",
  explanation,
});

export function scoreLoanApplication(input: LoanApplication): RiskAssessment {
  const contributions: RiskContribution[] = [];

  const checkingPoints = {
    overdrawn: 14,
    under_200: 8,
    above_200: -7,
    no_account: 11,
  }[input.checkingStatus];
  contributions.push(
    contribution(
      "checkingStatus",
      "Checking account position",
      checkingPoints,
      checkingPoints > 0
        ? "Limited or negative liquidity increases repayment pressure."
        : "A healthier checking position is a protective signal.",
    ),
  );

  const historyPoints = {
    critical: 17,
    delay: 10,
    existing_paid: 2,
    all_paid: -9,
    none: 5,
  }[input.creditHistory];
  contributions.push(
    contribution(
      "creditHistory",
      "Credit repayment history",
      historyPoints,
      historyPoints > 0
        ? "Past payment stress is one of the strongest observed risk drivers."
        : "Consistent repayment history reduces observed default risk.",
    ),
  );

  const durationPoints = input.durationMonths > 48 ? 12 : input.durationMonths > 36 ? 7 : input.durationMonths < 18 ? -3 : 2;
  contributions.push(
    contribution(
      "durationMonths",
      "Loan duration",
      durationPoints,
      durationPoints > 0
        ? "Longer exposure increases the time window for repayment stress."
        : "A shorter term reduces exposure duration.",
    ),
  );

  const amountPoints = input.creditAmount > 8000 ? 12 : input.creditAmount > 5000 ? 6 : input.creditAmount < 2000 ? -4 : 2;
  contributions.push(
    contribution(
      "creditAmount",
      "Requested amount",
      amountPoints,
      amountPoints > 0
        ? "The requested amount is high relative to the baseline training profile."
        : "A smaller request lowers the modeled exposure.",
    ),
  );

  const savingsPoints = {
    under_100: 12,
    unknown: 9,
    "100_500": 5,
    "500_1000": 0,
    above_1000: -7,
  }[input.savings];
  contributions.push(
    contribution(
      "savings",
      "Savings buffer",
      savingsPoints,
      savingsPoints > 0
        ? "A limited cash buffer may reduce resilience to income shocks."
        : "A stronger savings buffer supports repayment resilience.",
    ),
  );

  const employmentPoints = input.employmentYears < 1 ? 10 : input.employmentYears < 4 ? 5 : input.employmentYears >= 7 ? -5 : 0;
  contributions.push(
    contribution(
      "employmentYears",
      "Employment stability",
      employmentPoints,
      employmentPoints > 0
        ? "Short employment tenure creates additional income-stability uncertainty."
        : "Longer employment tenure is a protective stability signal.",
    ),
  );

  const installmentPoints = input.installmentRate >= 4 ? 10 : input.installmentRate === 3 ? 5 : -2;
  contributions.push(
    contribution(
      "installmentRate",
      "Installment burden",
      installmentPoints,
      installmentPoints > 0
        ? "A higher installment share can leave less disposable income for shocks."
        : "A lower installment share leaves more repayment headroom.",
    ),
  );

  const agePoints = input.ageYears < 25 ? 6 : input.ageYears > 50 ? -3 : 0;
  contributions.push(
    contribution(
      "ageYears",
      "Age profile",
      agePoints,
      agePoints > 0
        ? "The baseline model has less historical support for this age band."
        : "The age band is closer to the baseline population profile.",
    ),
  );

  const creditsPoints = input.existingCredits > 3 ? 7 : input.existingCredits === 0 ? -3 : 0;
  contributions.push(
    contribution(
      "existingCredits",
      "Existing bank credits",
      creditsPoints,
      creditsPoints > 0
        ? "Multiple active credits may indicate a higher aggregate obligation."
        : "Few existing credits reduce modeled obligation stacking.",
    ),
  );

  const housingPoints = input.housing === "rent" ? 4 : input.housing === "own" ? -4 : 1;
  contributions.push(
    contribution(
      "housing",
      "Housing profile",
      housingPoints,
      housingPoints > 0
        ? "The housing profile provides less collateral or stability signal in this baseline."
        : "The housing profile is a modest protective signal in this baseline.",
    ),
  );

  const rawScore = 28 + contributions.reduce((sum, item) => sum + item.value, 0);
  const riskScore = Math.round(clamp(rawScore, 5, 95));
  const probabilityOfDefault = Number(clamp(0.04 + riskScore * 0.0082, 0.04, 0.86).toFixed(3));
  const riskBand = riskScore <= 32 ? "low" : riskScore <= 58 ? "medium" : "high";
  const decision = riskScore <= 32 ? "approve" : riskScore <= 58 ? "review" : "decline";
  const confidence = Math.round(clamp(78 - Math.abs(50 - riskScore) * 0.2, 58, 88));

  const sorted = [...contributions].sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const recommendedActions =
    decision === "approve"
      ? ["Proceed with standard affordability checks.", "Record the final human decision and supporting evidence."]
      : decision === "review"
        ? ["Request income verification and current obligations.", "Consider a lower amount or shorter term before approval.", "Route to a senior reviewer for a documented decision."]
        : ["Do not auto-approve this application.", "Offer a manual review path with additional evidence.", "Consider a lower exposure, guarantor, or secured structure if policy allows."];

  return {
    riskScore,
    probabilityOfDefault,
    riskBand,
    decision,
    confidence,
    modelVersion: "baseline-uci-german-credit-v0.1",
    contributions: sorted,
    recommendedActions,
    disclaimer: "Decision support only. This baseline is not a regulated credit decision, does not use protected attributes, and requires local validation, calibration, fairness testing, human oversight, and legal review before production use.",
  };
}
