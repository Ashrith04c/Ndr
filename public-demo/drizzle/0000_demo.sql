CREATE TABLE IF NOT EXISTS demo_seed(part INTEGER PRIMARY KEY, body TEXT NOT NULL);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS demo_edits(visitor TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL, updated INTEGER NOT NULL, PRIMARY KEY(visitor,id));