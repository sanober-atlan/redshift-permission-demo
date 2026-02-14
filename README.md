# Redshift Permission Demo

This setup reproduces the Atlan Redshift crawler preflight check issue where preflight passes but the actual crawl fails due to insufficient permissions across multiple databases.

## What This Demonstrates

- User can connect to some databases but not others (simulates IAM GetClusterCredentials failure)
- User can see metadata via information_schema but cannot read actual table data
- Preflight checking only one database passes, but crawling all databases fails

## Quick Start

### Prerequisites
- Docker and Docker Compose installed
- PostgreSQL client (psql) - optional for testing

### Setup

1. Clone this repository:
```bash
git clone <your-repo-url>
cd redshift-demo
```

2. Start the database:
```bash
docker compose up -d
```

3. Wait a few seconds for initialization, then verify it's running:
```bash
docker ps
```

## Test the Setup

### Connect as Admin User (Full Access)
```bash
psql -h localhost -p 5439 -U admin_user -d dev
# Password: admin_password
```

Test admin access:
```sql
SELECT * FROM sample_schema.users;
\q
```

### Connect as Restricted User (Limited Access)
```bash
psql -h localhost -p 5439 -U restricted_user -d client_db
# Password: restricted_password
```

Test restricted access:
```sql
-- This works (metadata only)
SELECT table_name FROM information_schema.tables WHERE table_schema = 'sample_schema';

-- This fails (no data access)
SELECT * FROM sample_schema.users;

\q
```

### Test Multi-Database Access

Try connecting to different databases:
```bash
# This works
psql -h localhost -p 5439 -U restricted_user -d client_db

# This fails with authentication error
psql -h localhost -p 5439 -U restricted_user -d analytics_db
```

## Run the Enhanced Preflight Check Script
```bash
pip3 install -r requirements.txt
python3 enhanced_preflight_check.py
```

This will show:
- Scenario 1: No filters (fails on 2/4 databases)
- Scenario 2: With include filter (passes)
- Scenario 3: With exclude filter (passes)

## Database Structure

| Database | admin_user | restricted_user |
|----------|------------|-----------------|
| dev | ✅ Full access | ✅ Connect only, no data access |
| client_db | ✅ Full access | ✅ Connect only, no data access |
| analytics_db | ✅ Full access | ❌ Access denied |
| restricted_db | ✅ Full access | ❌ Access denied |

## Cleanup
```bash
docker compose down -v
```

## The Issue This Reproduces

1. Atlan preflight checks only the credential database (e.g., client_db)
2. Preflight passes ✅
3. Crawler discovers all 4 databases
4. Crawler tries to connect to all databases
5. Crawler fails on databases without access ❌

## The Solution

Enhanced preflight should validate access to ALL databases that will be crawled, not just the credential database.
