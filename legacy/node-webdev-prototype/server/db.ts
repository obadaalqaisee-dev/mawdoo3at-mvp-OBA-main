import { desc, eq } from "drizzle-orm";
import { drizzle } from "drizzle-orm/mysql2";
import { assessments, decisionEvents, InsertUser, users } from "../drizzle/schema";
import { ENV } from "./_core/env";

let _db: ReturnType<typeof drizzle> | null = null;

export async function getDb() {
  if (!_db && process.env.DATABASE_URL) {
    try {
      _db = drizzle(process.env.DATABASE_URL);
    } catch (error) {
      console.warn("[Database] Failed to connect:", error);
      _db = null;
    }
  }
  return _db;
}

export async function upsertUser(user: InsertUser): Promise<void> {
  if (!user.openId) throw new Error("User openId is required for upsert");
  const db = await getDb();
  if (!db) throw new Error("Database is not available");
  const values: InsertUser = { openId: user.openId };
  const updateSet: Record<string, unknown> = {};
  for (const field of ["name", "email", "loginMethod"] as const) {
    if (user[field] !== undefined) {
      values[field] = user[field] ?? null;
      updateSet[field] = user[field] ?? null;
    }
  }
  if (user.lastSignedIn !== undefined) {
    values.lastSignedIn = user.lastSignedIn;
    updateSet.lastSignedIn = user.lastSignedIn;
  } else {
    values.lastSignedIn = new Date();
    updateSet.lastSignedIn = new Date();
  }
  if (user.role !== undefined) {
    values.role = user.role;
    updateSet.role = user.role;
  } else if (user.openId === ENV.ownerOpenId) {
    values.role = "admin";
    updateSet.role = "admin";
  }
  await db.insert(users).values(values).onDuplicateKeyUpdate({ set: updateSet });
}

export async function getUserByOpenId(openId: string) {
  const db = await getDb();
  if (!db) return undefined;
  const result = await db.select().from(users).where(eq(users.openId, openId)).limit(1);
  return result[0];
}

export async function persistAssessment(input: {
  customerName: string;
  customerReference: string;
  application: Record<string, unknown>;
  riskScore: number;
  probabilityBps: number;
  riskBand: "low" | "medium" | "high";
  decision: "approve" | "review" | "decline";
  modelVersion: string;
}) {
  const db = await getDb();
  if (!db) return null;
  try {
    const inserted = await db.insert(assessments).values({
      customerName: input.customerName,
      customerReference: input.customerReference,
      input: input.application,
      riskScore: input.riskScore,
      probabilityBps: input.probabilityBps,
      riskBand: input.riskBand,
      decision: input.decision,
      modelVersion: input.modelVersion,
    });
    const id = Number(inserted[0].insertId);
    await db.insert(decisionEvents).values({
      assessmentId: id,
      eventType: "assessment_created",
      message: `Model assessment created with ${input.decision} recommendation.`,
      actor: "mawdoo3at-risk-engine",
    });
    return { id };
  } catch (error) {
    console.warn("[Database] Assessment tables are not ready; using demo persistence:", error);
    return null;
  }
}

export async function listRecentAssessments(limit = 6) {
  const db = await getDb();
  if (!db) return [];
  try {
    return await db.select().from(assessments).orderBy(desc(assessments.createdAt)).limit(limit);
  } catch (error) {
    console.warn("[Database] Assessment tables are not ready; returning demo activity:", error);
    return [];
  }
}
