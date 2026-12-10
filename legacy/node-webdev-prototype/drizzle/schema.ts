import { int, json, mysqlEnum, mysqlTable, text, timestamp, varchar } from "drizzle-orm/mysql-core";

export const users = mysqlTable("users", {
  id: int("id").autoincrement().primaryKey(),
  openId: varchar("openId", { length: 64 }).notNull().unique(),
  name: text("name"),
  email: varchar("email", { length: 320 }),
  loginMethod: varchar("loginMethod", { length: 64 }),
  role: mysqlEnum("role", ["user", "admin"]).default("user").notNull(),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
  lastSignedIn: timestamp("lastSignedIn").defaultNow().notNull(),
});

export const assessments = mysqlTable("assessments", {
  id: int("id").autoincrement().primaryKey(),
  customerName: varchar("customerName", { length: 120 }).notNull(),
  customerReference: varchar("customerReference", { length: 80 }).notNull(),
  input: json("input").notNull(),
  riskScore: int("riskScore").notNull(),
  probabilityBps: int("probabilityBps").notNull(),
  riskBand: mysqlEnum("riskBand", ["low", "medium", "high"]).notNull(),
  decision: mysqlEnum("decision", ["approve", "review", "decline"]).notNull(),
  modelVersion: varchar("modelVersion", { length: 80 }).notNull(),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
});

export const decisionEvents = mysqlTable("decisionEvents", {
  id: int("id").autoincrement().primaryKey(),
  assessmentId: int("assessmentId").notNull(),
  eventType: varchar("eventType", { length: 60 }).notNull(),
  message: text("message").notNull(),
  actor: varchar("actor", { length: 120 }).notNull(),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
});

export type User = typeof users.$inferSelect;
export type InsertUser = typeof users.$inferInsert;
export type Assessment = typeof assessments.$inferSelect;
export type InsertAssessment = typeof assessments.$inferInsert;
export type DecisionEvent = typeof decisionEvents.$inferSelect;
