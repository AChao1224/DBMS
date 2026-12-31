\set ON_ERROR_STOP on
\pset pager off

-- Valid sample. The first INSERT refers to an answer inserted later in the same
-- transaction, proving posts' two self-referencing FKs are deferrable.
BEGIN;
INSERT INTO posts (id, post_type_id, accepted_answer_id, parent_id, creation_date,
                   score, body, owner_user_id, last_activity_date, content_license)
VALUES (100, 1, 101, NULL, '2024-01-01 00:00:00+00', 3, '<p>q</p>', 1,
        '2024-01-01 00:00:00+00', 'CC BY-SA 4.0');
INSERT INTO posts (id, post_type_id, accepted_answer_id, parent_id, creation_date,
                   score, body, owner_user_id, last_activity_date, content_license)
VALUES (101, 2, NULL, 100, '2024-01-01 00:00:01+00', 5, '<p>a</p>', 2,
        '2024-01-01 00:00:01+00', 'CC BY-SA 4.0');
COMMIT;

INSERT INTO tags (id, tag_name, count) VALUES (1, 'python', 2);
INSERT INTO post_tag (post_id, tag_id) VALUES (100, 1), (101, 1);
INSERT INTO comments (id, post_id, score, text, creation_date, user_display_name, user_id, content_license)
VALUES (1, 100, 1, 'comment', '2024-01-02 00:00:00+00', 'bob', 2, 'CC BY-SA 4.0');
INSERT INTO post_history (id, post_id, post_history_type_id, revision_guid, creation_date,
                          user_id, user_display_name, text, content_license)
VALUES (1, 100, 2, '00000000-0000-0000-0000-000000000001', '2024-01-03 00:00:00+00',
        NULL, 'user1', '<p>old</p>', NULL);
INSERT INTO post_links (id, post_id, related_post_id, link_type_id, creation_date)
VALUES (1, 100, 101, 1, '2024-01-04 00:00:00+00');

DO $$
BEGIN
    BEGIN
        INSERT INTO tags (id, tag_name, count) VALUES (2, 'python', 1);
        RAISE EXCEPTION 'duplicate tag_name unexpectedly succeeded';
    EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'PASS duplicate tag_name rejected';
    END;

    BEGIN
        INSERT INTO tags (id, tag_name, count) VALUES (3, ' python ', 1);
        RAISE EXCEPTION 'untrimmed tag_name unexpectedly succeeded';
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS untrimmed tag_name rejected';
    END;

    BEGIN
        INSERT INTO tags (id, tag_name, count) VALUES (4, 'empty_count', -1);
        RAISE EXCEPTION 'negative tag count unexpectedly succeeded';
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS negative tag count rejected';
    END;

    BEGIN
        INSERT INTO posts (id, post_type_id, parent_id, creation_date, score, last_activity_date)
        VALUES (102, 1, 100, now(), 0, now());
        RAISE EXCEPTION 'question with parent unexpectedly succeeded';
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS question with parent rejected';
    END;

    BEGIN
        INSERT INTO posts (id, post_type_id, parent_id, creation_date, score, last_activity_date)
        VALUES (103, 2, NULL, now(), 0, now());
        RAISE EXCEPTION 'answer without parent unexpectedly succeeded';
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS answer without parent rejected';
    END;

    BEGIN
        INSERT INTO posts (id, post_type_id, accepted_answer_id, parent_id, creation_date, score, last_activity_date)
        VALUES (105, 2, 100, 100, now(), 0, now());
        RAISE EXCEPTION 'answer with accepted_answer_id unexpectedly succeeded';
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS accepted_answer_id on answer rejected';
    END;

    BEGIN
        INSERT INTO posts (id, post_type_id, parent_id, creation_date, score, last_activity_date, content_license)
        VALUES (104, 2, 100, now(), 0, now(), 'NOT-A-LICENSE');
        RAISE EXCEPTION 'bad content_license unexpectedly succeeded';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS bad content_license rejected';
    END;

    BEGIN
        INSERT INTO post_tag (post_id, tag_id) VALUES (100, 1);
        RAISE EXCEPTION 'duplicate post_tag unexpectedly succeeded';
    EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'PASS duplicate post_tag rejected';
    END;

    BEGIN
        INSERT INTO comments (id, post_id, score, text, creation_date, user_id)
        VALUES (2, 100, 0, 'x', now(), 999);
        RAISE EXCEPTION 'bad comments.user_id unexpectedly succeeded';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS bad comments.user_id rejected';
    END;

    BEGIN
        INSERT INTO comments (id, post_id, score, text, creation_date)
        VALUES (3, 999999, 0, 'x', now());
        RAISE EXCEPTION 'bad comments.post_id unexpectedly succeeded';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS bad comments.post_id rejected';
    END;

    BEGIN
        INSERT INTO post_history (id, post_id, post_history_type_id, creation_date)
        VALUES (2, 100, 999, now());
        RAISE EXCEPTION 'bad post_history_type_id unexpectedly succeeded';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS bad post_history_type_id rejected';
    END;

    BEGIN
        INSERT INTO post_links (id, post_id, related_post_id, link_type_id, creation_date)
        VALUES (2, 100, 101, 2, now());
        RAISE EXCEPTION 'bad link_type_id unexpectedly succeeded';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS bad link_type_id rejected';
    END;
END $$;

SELECT 'PASS valid/negative checks complete' AS result;
SELECT (SELECT count(*) FROM posts) AS posts,
       (SELECT count(*) FROM tags) AS tags,
       (SELECT count(*) FROM post_tag) AS post_tag,
       (SELECT count(*) FROM post_history) AS post_history;
