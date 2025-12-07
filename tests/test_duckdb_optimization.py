"""
Test DuckDB SQL Optimization vs Batch Filtering
Compares performance and validates both approaches produce same results.
"""

import sys
import time
from pathlib import Path

# Add servers directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / "servers"))

from client_cohort_server import (
    create_credit_band_comparison_cohort,
    create_credit_band_comparison_cohort_sql
)
from analytics_server import get_unified_segment_profiles, generate_segment_insights

def test_ontario_cards_comparison():
    """Compare batch filtering vs DuckDB SQL for Ontario cards."""
    
    print("=" * 80)
    print("TEST: Ontario Credit Cards - Batch Filtering vs DuckDB SQL")
    print("=" * 80)
    
    # Test 1: Old batch filtering approach
    print("\n--- Method 1: Batch Filtering (Original) ---")
    start_time = time.time()
    
    batch_result = create_credit_band_comparison_cohort.fn(
        product_type="card",
        province="ON"
    )
    
    batch_time = time.time() - start_time
    
    print(f"✓ Cohort created: {batch_result['cohort_name']}")
    print(f"✓ Total accounts: {batch_result['total_accounts']}")
    print(f"✓ Segments: {batch_result['total_segments']}")
    for seg in batch_result['segments']:
        print(f"  - {seg['segment_name']}: {seg['account_count']} accounts")
    print(f"⏱️  Time: {batch_time:.3f} seconds")
    
    # Test 2: New DuckDB SQL approach
    print("\n--- Method 2: DuckDB SQL (Optimized) ---")
    start_time = time.time()
    
    sql_result = create_credit_band_comparison_cohort_sql.fn(
        product_type="card",
        province="ON"
    )
    
    sql_time = time.time() - start_time
    
    if 'error' in sql_result:
        print(f"❌ Error: {sql_result['error']}")
        if 'sql_query' in sql_result:
            print(f"SQL Query:\n{sql_result['sql_query']}")
        return None
    
    print(f"✓ Cohort created: {sql_result['cohort_name']}")
    print(f"✓ Total accounts: {sql_result['total_accounts']}")
    print(f"✓ Segments: {sql_result['total_segments']}")
    for seg in sql_result['segments']:
        print(f"  - {seg['segment_name']}: {seg['account_count']} accounts")
    print(f"⏱️  Time: {sql_time:.3f} seconds")
    
    # Compare results
    print("\n--- Comparison ---")
    print(f"Batch Filtering: {batch_time:.3f}s")
    print(f"DuckDB SQL:      {sql_time:.3f}s")
    
    speedup = batch_time / sql_time
    print(f"Speedup:         {speedup:.2f}x")
    
    if speedup > 1:
        print(f"✓ DuckDB SQL is {speedup:.2f}x FASTER")
    else:
        print(f"⚠️  DuckDB SQL is {1/speedup:.2f}x slower")
    
    # Validate account counts match
    batch_total = batch_result['total_accounts']
    sql_total = sql_result['total_accounts']
    
    if batch_total == sql_total:
        print(f"✓ Account counts MATCH ({batch_total} accounts)")
    else:
        print(f"❌ Account counts DIFFER: Batch={batch_total}, SQL={sql_total}")
    
    return sql_result['cohort_id']


def test_bc_mortgages_comparison():
    """Compare batch filtering vs DuckDB SQL for BC mortgages."""
    
    print("\n" + "=" * 80)
    print("TEST: BC Mortgages - Batch Filtering vs DuckDB SQL")
    print("=" * 80)
    
    # Test 1: Old batch filtering approach
    print("\n--- Method 1: Batch Filtering (Original) ---")
    start_time = time.time()
    
    batch_result = create_credit_band_comparison_cohort.fn(
        product_type="mortgage",
        province="BC"
    )
    
    batch_time = time.time() - start_time
    
    print(f"✓ Cohort created: {batch_result['cohort_name']}")
    print(f"✓ Total accounts: {batch_result['total_accounts']}")
    print(f"✓ Segments: {batch_result['total_segments']}")
    for seg in batch_result['segments']:
        print(f"  - {seg['segment_name']}: {seg['account_count']} accounts")
    print(f"⏱️  Time: {batch_time:.3f} seconds")
    
    # Test 2: New DuckDB SQL approach
    print("\n--- Method 2: DuckDB SQL (Optimized) ---")
    start_time = time.time()
    
    sql_result = create_credit_band_comparison_cohort_sql.fn(
        product_type="mortgage",
        province="BC"
    )
    
    sql_time = time.time() - start_time
    
    if 'error' in sql_result:
        print(f"❌ Error: {sql_result['error']}")
        if 'sql_query' in sql_result:
            print(f"SQL Query:\n{sql_result['sql_query']}")
        return None
    
    print(f"✓ Cohort created: {sql_result['cohort_name']}")
    print(f"✓ Total accounts: {sql_result['total_accounts']}")
    print(f"✓ Segments: {sql_result['total_segments']}")
    for seg in sql_result['segments']:
        print(f"  - {seg['segment_name']}: {seg['account_count']} accounts")
    print(f"⏱️  Time: {sql_time:.3f} seconds")
    
    # Compare results
    print("\n--- Comparison ---")
    print(f"Batch Filtering: {batch_time:.3f}s")
    print(f"DuckDB SQL:      {sql_time:.3f}s")
    
    speedup = batch_time / sql_time
    print(f"Speedup:         {speedup:.2f}x")
    
    if speedup > 1:
        print(f"✓ DuckDB SQL is {speedup:.2f}x FASTER")
    else:
        print(f"⚠️  DuckDB SQL is {1/speedup:.2f}x slower")
    
    # Validate account counts match
    batch_total = batch_result['total_accounts']
    sql_total = sql_result['total_accounts']
    
    if batch_total == sql_total:
        print(f"✓ Account counts MATCH ({batch_total} accounts)")
    else:
        print(f"❌ Account counts DIFFER: Batch={batch_total}, SQL={sql_total}")
    
    return sql_result['cohort_id']


def test_full_workflow_with_sql():
    """Test complete workflow using DuckDB SQL cohort creation."""
    
    print("\n" + "=" * 80)
    print("TEST: Full Workflow with DuckDB SQL")
    print("=" * 80)
    
    # Step 1: Create cohort using DuckDB SQL (replaces 4+ calls)
    print("\n--- Step 1: Create Credit Band Comparison Cohort (SQL) ---")
    start_time = time.time()
    
    cohort_result = create_credit_band_comparison_cohort_sql.fn(
        product_type="card",
        province="ON"
    )
    
    step1_time = time.time() - start_time
    
    print(f"✓ Created cohort: {cohort_result['cohort_id']}")
    print(f"✓ Segments: {cohort_result['total_segments']}")
    print(f"✓ Total accounts: {cohort_result['total_accounts']}")
    print(f"⏱️  Time: {step1_time:.3f} seconds")
    
    # Step 2: Get unified profiles (replaces 2+ calls)
    print("\n--- Step 2: Get Unified Segment Profiles ---")
    start_time = time.time()
    
    profiles_result = get_unified_segment_profiles.fn(
        cohort_id=cohort_result['cohort_id'],
        product_type="card"
    )
    
    step2_time = time.time() - start_time
    
    print(f"✓ Retrieved profiles for {len(profiles_result['segments'])} segments")
    for seg in profiles_result['segments']:
        print(f"  - {seg['segment_name']}: {seg['account_count']} accounts")
        if 'origination' in seg:
            avg_score = seg['origination'].get('bureau_score', {})
            if isinstance(avg_score, dict):
                print(f"    • Avg Bureau Score: {avg_score.get('mean', 'N/A')}")
            else:
                print(f"    • Avg Bureau Score: {avg_score}")
    print(f"⏱️  Time: {step2_time:.3f} seconds")
    
    # Step 3: Generate insights (automated analysis)
    print("\n--- Step 3: Generate Automated Insights ---")
    start_time = time.time()
    
    insights_result = generate_segment_insights.fn(
        cohort_id=cohort_result['cohort_id'],
        product_type="card"
    )
    
    step3_time = time.time() - start_time
    
    if 'error' in insights_result:
        print(f"❌ Error generating insights: {insights_result['error']}")
        return
    
    print(f"✓ Generated {insights_result['total_insights']} insights")
    print("\nKey Insights:")
    for insight in insights_result['insights']:
        print(f"  • {insight}")
    
    if insights_result['recommendations']:
        print("\nRecommendations:")
        for rec in insights_result['recommendations']:
            print(f"  → {rec}")
    
    if insights_result['key_metrics']:
        print("\nKey Metrics:")
        for metric, value in insights_result['key_metrics'].items():
            print(f"  - {metric}: {value:,.2f}")
    
    print(f"\n⏱️  Time: {step3_time:.3f} seconds")
    
    # Summary
    total_time = step1_time + step2_time + step3_time
    print("\n" + "=" * 80)
    print("WORKFLOW SUMMARY")
    print("=" * 80)
    print(f"Step 1 (SQL Cohort):  {step1_time:.3f}s")
    print(f"Step 2 (Profiles):    {step2_time:.3f}s")
    print(f"Step 3 (Insights):    {step3_time:.3f}s")
    print(f"─" * 40)
    print(f"Total Time:           {total_time:.3f}s")
    print(f"\n✓ Complete analysis in {total_time:.3f} seconds with just 3 tool calls!")


if __name__ == "__main__":
    # Run all tests
    test_ontario_cards_comparison()
    test_bc_mortgages_comparison()
    test_full_workflow_with_sql()
    
    print("\n" + "=" * 80)
    print("ALL TESTS COMPLETED")
    print("=" * 80)
