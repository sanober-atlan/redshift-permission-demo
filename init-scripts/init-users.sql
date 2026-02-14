-- Create a restricted user
CREATE USER restricted_user WITH PASSWORD 'restricted_password';

-- Grant CONNECT privilege to the database
GRANT CONNECT ON DATABASE dev TO restricted_user;

-- Grant USAGE on information_schema (this is implicit but we'll be explicit)
-- information_schema is accessible by default to all users

-- Create a sample schema and table for testing
CREATE SCHEMA IF NOT EXISTS sample_schema;

-- Create a sample table
CREATE TABLE sample_schema.users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50),
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO sample_schema.users (username, email) VALUES
    ('john_doe', 'john@example.com'),
    ('jane_smith', 'jane@example.com'),
    ('bob_wilson', 'bob@example.com');

-- Create another schema for additional testing
CREATE SCHEMA IF NOT EXISTS private_schema;

CREATE TABLE private_schema.sensitive_data (
    id SERIAL PRIMARY KEY,
    secret_value VARCHAR(255)
);

INSERT INTO private_schema.sensitive_data (secret_value) VALUES
    ('This is confidential information'),
    ('Another secret');

-- Revoke default permissions from PUBLIC (all users)
REVOKE ALL ON DATABASE dev FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA sample_schema FROM PUBLIC;
REVOKE ALL ON SCHEMA private_schema FROM PUBLIC;

-- Grant admin_user full privileges (superuser-like)
GRANT ALL PRIVILEGES ON DATABASE dev TO admin_user;
GRANT ALL PRIVILEGES ON SCHEMA public TO admin_user;
GRANT ALL PRIVILEGES ON SCHEMA sample_schema TO admin_user;
GRANT ALL PRIVILEGES ON SCHEMA private_schema TO admin_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO admin_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA sample_schema TO admin_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA private_schema TO admin_user;

-- For restricted_user: only CONNECT to database
-- They will have access to information_schema by default
-- No explicit access to user-created schemas or tables
GRANT CONNECT ON DATABASE dev TO restricted_user;

-- Optional: Grant USAGE on public schema if you want them to see it exists
-- but no access to tables within it
-- GRANT USAGE ON SCHEMA public TO restricted_user;

-- Set default privileges for future objects (optional)
ALTER DEFAULT PRIVILEGES IN SCHEMA sample_schema GRANT ALL ON TABLES TO admin_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA private_schema GRANT ALL ON TABLES TO admin_user;

-- Display confirmation
SELECT 'Users created successfully!' as status;
