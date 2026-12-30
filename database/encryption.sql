-- Runs once, when the database is created. Not in "public": adopt-clinic renames that schema.
CREATE SCHEMA tde;
CREATE EXTENSION pg_tde SCHEMA tde;
SELECT tde.pg_tde_add_global_key_provider_file('file', '/keys/pg_tde.keyring');
SELECT tde.pg_tde_create_key_using_global_key_provider('medvoice', 'file');
SELECT tde.pg_tde_set_default_key_using_global_key_provider('medvoice', 'file');
ALTER SYSTEM SET default_table_access_method = 'tde_heap';
ALTER SYSTEM SET pg_tde.enforce_encryption = on;
ALTER SYSTEM SET pg_tde.wal_encrypt = on;
