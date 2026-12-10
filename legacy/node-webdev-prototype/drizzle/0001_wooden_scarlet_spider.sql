CREATE TABLE `assessments` (
	`id` int AUTO_INCREMENT NOT NULL,
	`customerName` varchar(120) NOT NULL,
	`customerReference` varchar(80) NOT NULL,
	`input` json NOT NULL,
	`riskScore` int NOT NULL,
	`probabilityBps` int NOT NULL,
	`riskBand` enum('low','medium','high') NOT NULL,
	`decision` enum('approve','review','decline') NOT NULL,
	`modelVersion` varchar(80) NOT NULL,
	`createdAt` timestamp NOT NULL DEFAULT (now()),
	`updatedAt` timestamp NOT NULL DEFAULT (now()) ON UPDATE CURRENT_TIMESTAMP,
	CONSTRAINT `assessments_id` PRIMARY KEY(`id`)
);
--> statement-breakpoint
CREATE TABLE `decisionEvents` (
	`id` int AUTO_INCREMENT NOT NULL,
	`assessmentId` int NOT NULL,
	`eventType` varchar(60) NOT NULL,
	`message` text NOT NULL,
	`actor` varchar(120) NOT NULL,
	`createdAt` timestamp NOT NULL DEFAULT (now()),
	CONSTRAINT `decisionEvents_id` PRIMARY KEY(`id`)
);
