-- Development seed data. Everything in this file is FAKE and safe to commit:
-- example.com emails, documented passwords, and short-lived throwaway tokens.
--
--   username | password          | role
--   ---------+-------------------+------
--   devuser  | devuser-password  | regular user
--   devadmin | devadmin-password | admin
--
-- Tokens expire 30 days after the database is created (see bin/db).
PRAGMA foreign_keys = ON;

INSERT INTO users(username, password, email, created) VALUES
('devuser', '$2b$12$6OX0EuLivFa46g6L1qnZAeHAlH0TX6r39.Lh.4g38uYXg3VMu6.tS', 'devuser@example.com', CURRENT_TIMESTAMP),
('devadmin', '$2b$12$Uhn4hsm/JlzZ5utSNf5.muFRwpmdRqkslNaFeIvcfbsYFILMx2NLK', 'devadmin@example.com', CURRENT_TIMESTAMP);

INSERT INTO tokens(owner, token, expires, uses) VALUES
('devuser', 'dev-token-user--not-a-secret', datetime('now', '+30 days'), 100),
('devadmin', 'dev-token-admin-not-a-secret', datetime('now', '+30 days'), 1000);

INSERT INTO admins(username) VALUES
('devadmin');
