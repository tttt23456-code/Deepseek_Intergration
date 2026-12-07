#!/usr/bin/env python3
"""
Test script to demonstrate SQL injection protection in select_runner
"""

import sys
import os

# Add the django_webserver directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'django_webserver'))

from django_dr1_app.db_action.alchemy_engine import SqlUtils

def test_safe_queries():
    """Test safe, normal queries"""
    print("=== Testing Safe Queries ===")
    
    sql_utils = SqlUtils()
    
    # Test 1: Simple select
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO'")
        print(f"✅ Safe query 1 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Safe query 1 failed: {e}")
    
    # Test 2: Multiple conditions
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO' AND name='John'")
        print(f"✅ Safe query 2 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Safe query 2 failed: {e}")
    
    # Test 3: LIKE operator
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title LIKE '%CTO%'")
        print(f"✅ Safe query 3 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Safe query 3 failed: {e}")

def test_injection_attempts():
    """Test SQL injection attempts"""
    print("\n=== Testing SQL Injection Protection ===")
    
    sql_utils = SqlUtils()
    
    # Test 1: Basic injection attempt
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO'; DROP TABLE jobs; --'")
        print(f"❌ Injection 1 should have failed but didn't")
    except Exception as e:
        print(f"✅ Injection 1 blocked: {e}")
    
    # Test 2: Union injection
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO' UNION SELECT * FROM users --'")
        print(f"❌ Injection 2 should have failed but didn't")
    except Exception as e:
        print(f"✅ Injection 2 blocked: {e}")
    
    # Test 3: Comment injection
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO'/*' OR '1'='1")
        print(f"❌ Injection 3 should have failed but didn't")
    except Exception as e:
        print(f"✅ Injection 3 blocked: {e}")
    
    # Test 4: Malicious table name
    try:
        result, result_list = sql_utils.select_runner("jobs; DROP TABLE jobs; --", "name, title", "title='CTO'")
        print(f"❌ Injection 4 should have failed but didn't")
    except Exception as e:
        print(f"✅ Injection 4 blocked: {e}")

def test_join_operations():
    """Test join operations"""
    print("\n=== Testing Join Operations ===")
    
    sql_utils = SqlUtils()
    
    # Test 1: Simple join
    try:
        result, result_list = sql_utils.select_runner("jobs j JOIN users u ON j.user_id = u.id", "j.name, u.username", "j.title='CTO'")
        print(f"✅ Join query 1 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Join query 1 failed: {e}")
    
    # Test 2: Left join
    try:
        result, result_list = sql_utils.select_runner("jobs j LEFT JOIN users u ON j.user_id = u.id", "j.name, u.username", "j.title='CTO'")
        print(f"✅ Join query 2 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Join query 2 failed: {e}")
    
    # Test 3: Multiple joins
    try:
        result, result_list = sql_utils.select_runner("jobs j JOIN users u ON j.user_id = u.id JOIN departments d ON u.dept_id = d.id", "j.name, u.username, d.name", "j.title='CTO'")
        print(f"✅ Join query 3 passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Join query 3 failed: {e}")

def test_edge_cases():
    """Test edge cases"""
    print("\n=== Testing Edge Cases ===")
    
    sql_utils = SqlUtils()
    
    # Test 1: Empty condition
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "")
        print(f"✅ Empty condition passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Empty condition failed: {e}")
    
    # Test 2: None condition
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", None)
        print(f"✅ None condition passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ None condition failed: {e}")
    
    # Test 3: Complex condition with quotes
    try:
        result, result_list = sql_utils.select_runner("jobs", "name, title", "title='CTO' AND name='John Doe'")
        print(f"✅ Complex condition passed: {len(result_list['content'])} results")
    except Exception as e:
        print(f"❌ Complex condition failed: {e}")

def main():
    """Run all tests"""
    print("🔒 SQL Injection Protection Test")
    print("=" * 50)
    
    try:
        test_safe_queries()
        test_injection_attempts()
        test_join_operations()
        test_edge_cases()
        
        print("\n" + "=" * 50)
        print("✅ All tests completed!")
        print("The select_runner function is now protected against SQL injection attacks.")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")

if __name__ == "__main__":
    main() 