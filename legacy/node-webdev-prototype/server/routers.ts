import { z } from "zod";
import { createCreditAgentBrief } from "./ai/creditAgent";
import { listRecentAssessments, persistAssessment } from "./db";
import { loanApplicationSchema, scoreLoanApplication } from "./risk/model";
import { publicProcedure, router } from "./_core/trpc";
import { COOKIE_NAME } from "@shared/const";
import { getSessionCookieOptions } from "./_core/cookies";

let demoId = 1000;
const demoEvents: Array<{ id: string; eventType: string; message: string; createdAt: string }> = [];

export const appRouter = router({
  auth: router({
    me: publicProcedure.query(opts => opts.ctx.user),
    logout: publicProcedure.mutation(({ ctx }) => {
      const cookieOptions = getSessionCookieOptions(ctx.req);
      ctx.res.clearCookie(COOKIE_NAME, { ...cookieOptions, maxAge: -1 });
      return { success: true } as const;
    }),
  }),

  system: router({
    health: publicProcedure.query(() => ({ status: "ok", service: "mawdoo3at-api" })),
  }),

  assessment: router({
    evaluate: publicProcedure
      .input(loanApplicationSchema)
      .mutation(async ({ input }) => {
        const result = scoreLoanApplication(input);
        const stored = await persistAssessment({
          customerName: input.customerName,
          customerReference: input.customerReference,
          application: input,
          riskScore: result.riskScore,
          probabilityBps: Math.round(result.probabilityOfDefault * 10_000),
          riskBand: result.riskBand,
          decision: result.decision,
          modelVersion: result.modelVersion,
        });
        const id = stored?.id ?? ++demoId;
        demoEvents.unshift({
          id: String(id),
          eventType: "assessment_created",
          message: `Model assessment created with ${result.decision} recommendation.`,
          createdAt: new Date().toISOString(),
        });
        return { id, input, result };
      }),

    recent: publicProcedure.query(async () => {
      const persisted = await listRecentAssessments();
      if (persisted.length > 0) {
        return persisted.map(item => ({
          id: item.id,
          customerName: item.customerName,
          customerReference: item.customerReference,
          riskScore: item.riskScore,
          probabilityOfDefault: item.probabilityBps / 10_000,
          riskBand: item.riskBand,
          decision: item.decision,
          createdAt: item.createdAt,
        }));
      }
      return demoEvents.slice(0, 6).map((event, index) => ({
        id: event.id,
        customerName: index === 0 ? "Demo application" : "Sample applicant",
        customerReference: `DEMO-${event.id}`,
        riskScore: 38 + index * 5,
        probabilityOfDefault: 0.28 + index * 0.04,
        riskBand: index < 2 ? "medium" : "high",
        decision: index < 1 ? "review" : "decline",
        createdAt: event.createdAt,
      }));
    }),

    event: publicProcedure
      .input(
        z.object({
          assessmentId: z.union([z.number().int().positive(), z.string().min(1)]),
          eventType: z.enum(["human_approved", "human_declined", "manual_review", "note_added"]),
          message: z.string().trim().min(2).max(500),
        }),
      )
      .mutation(({ input }) => {
        const event = {
          id: `${input.assessmentId}-${Date.now()}`,
          eventType: input.eventType,
          message: input.message,
          createdAt: new Date().toISOString(),
        };
        demoEvents.unshift(event);
        return { success: true, event };
      }),
  }),

  agent: router({
    brief: publicProcedure
      .input(loanApplicationSchema)
      .mutation(async ({ input }) => {
        const result = scoreLoanApplication(input);
        const brief = await createCreditAgentBrief(input, result);
        return { result, brief };
      }),
  }),
});

export type AppRouter = typeof appRouter;
