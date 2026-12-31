\pset pager off
\pset border 2
\dt+ post_types
\dt+ link_types
\dt+ history_types
\dt+ content_license
\dt+ tags
\dt+ post_tag
\dt+ posts
\dt+ comments
\dt+ post_history
\dt+ post_links
\d+ post_types
\d+ link_types
\d+ history_types
\d+ content_license
\d+ tags
\d+ post_tag
\d+ posts
\d+ comments
\d+ post_history
\d+ post_links
\echo '--- seed counts ---'
SELECT (SELECT count(*) FROM post_types) AS post_types,
       (SELECT count(*) FROM link_types) AS link_types,
       (SELECT count(*) FROM history_types) AS history_types,
       (SELECT count(*) FROM content_license) AS content_license;
\echo '--- constraints on content tables ---'
SELECT conrelid::regclass AS table_name,
       conname,
       contype,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace
  AND conrelid::regclass::text IN
      ('post_types','link_types','history_types','content_license','tags',
       'post_tag','posts','comments','post_history','post_links')
ORDER BY table_name, contype, conname;
