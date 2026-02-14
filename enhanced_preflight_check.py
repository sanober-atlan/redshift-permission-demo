#!/usr/bin/env python3
"""
Enhanced Redshift Preflight Check
Validates access to ALL databases that will be crawled, not just the credential database.
"""

import psycopg2
from typing import List, Dict, Tuple
from dataclasses import dataclass

@dataclass
class PreflightResult:
    database: str
    can_connect: bool
    error: str = None


class RedshiftPreflightChecker:
    def __init__(self, host: str, port: int, username: str, password: str, credential_database: str):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.credential_database = credential_database
    
    def get_connection(self, database: str):
        """Establish connection to a specific database"""
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            database=database,
            user=self.username,
            password=self.password
        )
    
    def discover_databases(self) -> List[str]:
        """Discover all databases on the cluster (mimics what the crawler does)"""
        print(f"\n🔍 Step 1: Discovering databases via credential database '{self.credential_database}'...")
        
        try:
            conn = self.get_connection(self.credential_database)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT datname 
                FROM pg_database 
                WHERE datistemplate = false 
                AND datname NOT IN ('postgres')
                ORDER BY datname
            """)
            
            databases = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            
            print(f"   ✅ Found {len(databases)} databases: {databases}")
            return databases
            
        except Exception as e:
            print(f"   ❌ Failed to discover databases: {e}")
            raise
    
    def test_database_access(self, database: str) -> PreflightResult:
        """Test if we can actually connect to a database (mimics GetClusterCredentials + connection)"""
        try:
            conn = self.get_connection(database)
            
            # Try to query something simple to verify we have access
            cursor = conn.cursor()
            cursor.execute("SELECT current_database(), current_user")
            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return PreflightResult(database=database, can_connect=True)
            
        except psycopg2.OperationalError as e:
            # This mimics IAM GetClusterCredentials failure or connection denial
            error_msg = str(e)
            if "authentication failed" in error_msg or "FATAL" in error_msg:
                return PreflightResult(
                    database=database, 
                    can_connect=False,
                    error="Access denied (IAM or database level)"
                )
            return PreflightResult(database=database, can_connect=False, error=str(e))
        
        except Exception as e:
            return PreflightResult(database=database, can_connect=False, error=str(e))
    
    def run_enhanced_preflight(self, include_filter: List[str] = None, 
                               exclude_filter: List[str] = None) -> Tuple[bool, List[PreflightResult]]:
        """
        Enhanced preflight that validates access to ALL databases that will be crawled.
        
        Returns: (success: bool, results: List[PreflightResult])
        """
        print("\n" + "="*80)
        print("🚀 ENHANCED PREFLIGHT CHECK")
        print("="*80)
        
        # Step 1: Discover all databases
        all_databases = self.discover_databases()
        
        # Step 2: Apply filters (if any)
        target_databases = all_databases.copy()
        
        if include_filter:
            target_databases = [db for db in target_databases if db in include_filter]
            print(f"\n📋 Include filter applied: {include_filter}")
            print(f"   Targeting: {target_databases}")
        
        if exclude_filter:
            target_databases = [db for db in target_databases if db not in exclude_filter]
            print(f"\n🚫 Exclude filter applied: {exclude_filter}")
            print(f"   Targeting: {target_databases}")
        
        if not include_filter and not exclude_filter:
            print(f"\n⚠️  No filters configured - will attempt to crawl ALL {len(target_databases)} databases")
        
        # Step 3: Test access to each target database
        print(f"\n🔐 Step 2: Validating access to all {len(target_databases)} target databases...")
        print("-" * 80)
        
        results = []
        accessible_count = 0
        
        for database in target_databases:
            result = self.test_database_access(database)
            results.append(result)
            
            if result.can_connect:
                print(f"   ✅ {database}: Accessible")
                accessible_count += 1
            else:
                print(f"   ❌ {database}: {result.error}")
        
        print("-" * 80)
        
        # Step 4: Determine overall status
        all_accessible = accessible_count == len(target_databases)
        
        print(f"\n📊 PREFLIGHT SUMMARY")
        print(f"   Total databases discovered: {len(all_databases)}")
        print(f"   Target databases (after filters): {len(target_databases)}")
        print(f"   Accessible: {accessible_count}/{len(target_databases)}")
        print(f"   Inaccessible: {len(target_databases) - accessible_count}/{len(target_databases)}")
        
        if all_accessible:
            print(f"\n✅ PREFLIGHT PASSED: All target databases are accessible")
            return True, results
        else:
            print(f"\n❌ PREFLIGHT FAILED: Some target databases are not accessible")
            print(f"\n💡 RECOMMENDATIONS:")
            print(f"   1. Grant IAM redshift:GetClusterCredentials for inaccessible databases, OR")
            print(f"   2. Add include filter to only target accessible databases: {[r.database for r in results if r.can_connect]}")
            return False, results


def main():
    """Demo the enhanced preflight check"""
    
    # Configuration (matching your local setup)
    checker = RedshiftPreflightChecker(
        host="localhost",
        port=5439,
        username="restricted_user",
        password="restricted_password",
        credential_database="client_db"
    )
    
    print("\n" + "="*80)
    print("SCENARIO 1: No filters (current behavior - causes failures)")
    print("="*80)
    success, results = checker.run_enhanced_preflight()
    
    print("\n\n" + "="*80)
    print("SCENARIO 2: With include filter (recommended solution)")
    print("="*80)
    success, results = checker.run_enhanced_preflight(include_filter=["client_db", "dev"])
    
    print("\n\n" + "="*80)
    print("SCENARIO 3: With exclude filter (alternative solution)")
    print("="*80)
    success, results = checker.run_enhanced_preflight(exclude_filter=["analytics_db", "restricted_db"])


if __name__ == "__main__":
    main()
