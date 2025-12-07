"""
Test JSON serialization of performance analytics results
"""

import sys
import json
from pathlib import Path

# Add servers directory to path
servers_dir = Path(__file__).parent.parent / "servers"
sys.path.insert(0, str(servers_dir))

import performance_analytics_server as perf_server
import client_cohort_server as cohort_server

# Access the underlying functions
get_current_cohort_snapshot = perf_server.get_current_cohort_snapshot.fn
create_credit_band_comparison_cohort_sql = cohort_server.create_credit_band_comparison_cohort_sql.fn

print("="*80)
print("JSON SERIALIZATION TEST")
print("="*80)

# Create test cohort
print("\n1. Creating Ontario cards cohort...")
cohort_result = create_credit_band_comparison_cohort_sql(
    product_type="card",
    province="ON",
    credit_bands=[
        {"name": "Superprime", "min_bureau_score": 750, "max_bureau_score": 900},
        {"name": "Prime", "min_bureau_score": 650, "max_bureau_score": 749},
        {"name": "Subprime", "min_bureau_score": 300, "max_bureau_score": 649}
    ]
)
cohort_id = cohort_result["cohort_id"]
print(f"✓ Created cohort: {cohort_id}")

# Get current snapshot
print("\n2. Getting current performance snapshot...")
result = get_current_cohort_snapshot(
    cohort_id=cohort_id,
    product_type="card",
    comparison_dimension="segment"
)

print(f"✓ Retrieved snapshot for date: {result['snapshot_date']}")

# Test JSON serialization
print("\n3. Testing JSON serialization...")
try:
    json_str = json.dumps(result, indent=2)
    print("✅ JSON serialization SUCCESSFUL!")
    
    # Print sample of serialized data
    print("\nSample serialized output (first 500 chars):")
    print(json_str[:500] + "...")
    
    # Verify we can parse it back
    parsed = json.loads(json_str)
    print("\n✓ JSON parsing successful")
    print(f"✓ Cohort ID: {parsed['cohort_id']}")
    print(f"✓ Segments: {list(parsed['data'].keys())}")
    
    # Check data types
    superprime = parsed['data']['Superprime']
    print(f"\n✓ Data types:")
    print(f"  - account_count: {type(superprime['account_count']).__name__} = {superprime['account_count']}")
    print(f"  - total_balance: {type(superprime['total_balance']).__name__} = {superprime['total_balance']}")
    print(f"  - avg_balance: {type(superprime['avg_balance']).__name__} = {superprime['avg_balance']}")
    print(f"  - delinquency_rate_units: {type(superprime['delinquency_rate_units']).__name__} = {superprime['delinquency_rate_units']}")
    print(f"  - utilization_rate: {type(superprime['utilization_rate']).__name__} = {superprime['utilization_rate']}")
    
    # Verify all are native Python types
    assert isinstance(superprime['account_count'], int), "account_count should be int"
    assert isinstance(superprime['total_balance'], float), "total_balance should be float"
    assert isinstance(superprime['avg_balance'], float), "avg_balance should be float"
    assert isinstance(superprime['delinquency_rate_units'], float), "delinquency_rate_units should be float"
    assert isinstance(superprime['utilization_rate'], float), "utilization_rate should be float"
    
    print("\n✅ All data types are native Python types (not numpy)")
    print("\n" + "="*80)
    print("SERIALIZATION TEST PASSED - Tool is ready for Claude Desktop!")
    print("="*80)
    
except TypeError as e:
    print(f"\n❌ JSON serialization FAILED: {e}")
    print("\nThis would cause the tool to fail in Claude Desktop.")
    sys.exit(1)
