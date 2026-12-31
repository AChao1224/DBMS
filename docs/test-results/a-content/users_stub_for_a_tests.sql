-- Minimal B-side users stub ONLY for A's local DDL/constraint validation.
-- Not part of A's deliverable and never used as production 020.
CREATE TABLE users (
    id bigint PRIMARY KEY,
    display_name varchar(150)
);
INSERT INTO users (id, display_name) VALUES
    (-1, 'Community'),
    (1, 'alice'),
    (2, 'bob');
