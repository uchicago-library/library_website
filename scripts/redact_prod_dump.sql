-- Redact personal data from a copy of the production database, so it can be
-- used for local development, reports and migration tests.
--
-- Run it on a scratch database restored from the dump, never on production
-- and never on the raw dump's only copy. From the workspace's docker stack:
--
--   docker compose cp prod.dump db:/tmp/prod.dump
--   docker compose exec db createdb -U vagrant redact_tmp
--   docker compose exec db pg_restore -U vagrant -d redact_tmp --no-owner --no-acl /tmp/prod.dump
--   docker compose cp scripts/redact_prod_dump.sql db:/tmp/
--   docker compose exec db psql -U vagrant -d redact_tmp -v confirm_scratch=1 -f /tmp/redact_prod_dump.sql
--   docker compose exec db pg_dump -U vagrant -Fc -f /tmp/prod-redacted.dump redact_tmp
--   docker compose cp db:/tmp/prod-redacted.dump .
--   docker compose exec db sh -c 'rm /tmp/prod.dump && dropdb -U vagrant redact_tmp'
--
-- Then delete the raw dump, restore prod-redacted.dump into lib_www_dev, run
-- ./manage.py migrate, ./manage.py update_index (the search index still
-- holds the old text) and ./manage.py createsuperuser for yourself.
--
-- Add -v redact_names=1 to replace staff members' names too, in their staff
-- pages, titles, slugs and revisions. Names in free text (bios, news, page
-- bodies) stay either way: they are public on the website already.
--
-- What changes:
-- - every user: username (the staff page's pseudonymous CNetID when they
--   match, so "who edited what" reports still line up), name, email
--   (e@ma.il), password (1234; no one logs in with these accounts);
-- - deleted: sessions, form submissions, the Django admin log; emptied:
--   Wagtail comments, workflow comments, avatars;
-- - staff: CNetIDs (cnet<page id>), Chicago IDs, emails, phone numbers; the
--   excluded CNetIDs list; Loop units' internal and staff-only emails and
--   phones;
-- - the revisions of those pages: the same values inside their content.
-- Public contact details (unit, location and Ask a Librarian emails and
-- phones) are left as they are.
--
-- It runs in one transaction: on any error nothing changes.

\set ON_ERROR_STOP on

\if :{?confirm_scratch}
\else
  \echo 'Refusing to run: pass -v confirm_scratch=1 to confirm this is a scratch copy.'
  \quit
\endif

BEGIN;

-- Pseudonyms for CNetIDs, shared by users and staff pages.
CREATE TEMPORARY TABLE cnetid_map AS
SELECT DISTINCT ON (cnetid) cnetid, 'cnet' || page_ptr_id AS pseudonym
FROM staff_staffpage
WHERE cnetid <> ''
ORDER BY cnetid, page_ptr_id;

-- Users
UPDATE auth_user u
SET username = COALESCE(
        (SELECT m.pseudonym FROM cnetid_map m WHERE m.cnetid = u.username),
        'user' || u.id),
    first_name = 'User',
    last_name = u.id::text,
    email = 'e@ma.il',
    -- 1234, hashed by Django's default hasher.
    password = 'pbkdf2_sha256$1000000$redacted0000salt$Lua4UL/58kwvZ/jcj9a0XwFU2SdxCTyNkNDFv4aPTCg=';

TRUNCATE django_session;
DELETE FROM wagtailforms_formsubmission;
DELETE FROM django_admin_log;
UPDATE wagtailcore_comment SET text = 'Comment redacted.';
UPDATE wagtailcore_commentreply SET text = 'Reply redacted.';
UPDATE wagtailcore_taskstate SET comment = '' WHERE comment <> '';
UPDATE wagtailusers_userprofile SET avatar = '' WHERE avatar <> '';

-- Staff
UPDATE public_staffpublicpage p
SET cnetid = COALESCE(
        (SELECT m.pseudonym FROM cnetid_map m WHERE m.cnetid = p.cnetid),
        'cnet' || p.page_ptr_id)
WHERE p.cnetid IS NOT NULL AND p.cnetid <> '';
UPDATE staff_staffpage s
SET cnetid = m.pseudonym
FROM cnetid_map m
WHERE s.cnetid = m.cnetid;
UPDATE staff_staffpage SET chicago_id = '' WHERE chicago_id <> '';
UPDATE staff_staffpageemailaddresses SET email = 'e@ma.il';
UPDATE staff_staffpagephonefacultyexchange SET phone_number = '773-555-0100'
WHERE phone_number <> '';
UPDATE site_settings_excludedcnetid SET cnetid = 'cnet-excluded-' || id, note = '';
UPDATE intranetunits_intranetunitspage
SET internal_email = CASE WHEN internal_email <> '' THEN 'e@ma.il' ELSE '' END,
    staff_only_email = CASE WHEN staff_only_email <> '' THEN 'e@ma.il' ELSE '' END,
    internal_phone_number = CASE WHEN internal_phone_number <> '' THEN '773-555-0100' ELSE '' END;

-- Revisions keep copies of every field: replace the same values in the
-- revisions of staff pages and Loop units.
UPDATE wagtailcore_revision
SET content = regexp_replace(
        regexp_replace(
            regexp_replace(
                regexp_replace(content::text,
                    '"cnetid": "[^"]*"', '"cnetid": "redacted"', 'g'),
                '"chicago_id": "[^"]*"', '"chicago_id": ""', 'g'),
            '"(email|internal_email|staff_only_email)": "[^"]+"', '"\1": "e@ma.il"', 'g'),
        '"(phone_number|internal_phone_number)": "[^"]+"', '"\1": "773-555-0100"', 'g')::jsonb
WHERE object_id IN (
    SELECT page_ptr_id::text FROM staff_staffpage
    UNION SELECT page_ptr_id::text FROM public_staffpublicpage
    UNION SELECT page_ptr_id::text FROM intranetunits_intranetunitspage);

\if :{?redact_names}
  -- Staff names, in their structured places.
  UPDATE staff_staffpage
  SET first_name = 'Staff',
      middle_name = '',
      last_name = 'Member ' || page_ptr_id,
      display_name = 'Staff Member ' || page_ptr_id,
      official_name = 'Member ' || page_ptr_id || ', Staff';
  UPDATE wagtailcore_page p
  SET title = 'Staff Member ' || p.id,
      draft_title = 'Staff Member ' || p.id,
      seo_title = '',
      slug = 'staff-member-' || p.id,
      url_path = regexp_replace(p.url_path, '[^/]+/$', 'staff-member-' || p.id || '/')
  WHERE p.id IN (SELECT page_ptr_id FROM staff_staffpage);
  UPDATE wagtailcore_revision r
  SET object_str = 'Staff Member ' || r.object_id,
      content = regexp_replace(
          regexp_replace(r.content::text,
              '"(title|draft_title|display_name|official_name)": "[^"]*"',
              '"\1": "Staff Member ' || r.object_id || '"', 'g'),
          '"slug": "[^"]*"', '"slug": "staff-member-' || r.object_id || '"', 'g')::jsonb
  WHERE r.object_id IN (SELECT page_ptr_id::text FROM staff_staffpage);
  UPDATE wagtailcore_pagelogentry SET label = 'Staff Member ' || page_id
  WHERE page_id IN (SELECT page_ptr_id FROM staff_staffpage);
\endif

COMMIT;

\echo 'Redacted. Run ./manage.py update_index after restoring this copy.'
