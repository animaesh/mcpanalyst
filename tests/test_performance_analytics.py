"""
Comprehensive test suite for Performance Analytics Server

Tests all 3 tools across:
- 6 metrics (writeoff_rate, delinquency_rate, balance, close_rate, prepayment_rate, utilization_rate)
- 2 products (card, mortgage)
- 2 metric bases (units, dollars)
- 2 cumulative options (period, cumulative)
- 3 comparison dimensions (segment, vintage_quarter, both)
"""

import sys
from pathlib import Path

# Add servers directory to path
servers_dir = Path(__file__).parent.parent / "servers"
sys.path.insert(0, str(servers_dir))

import performance_analytics_server as perf_server
import client_cohort_server as cohort_server
import time

# Access the underlying functions, not the decorated tools
get_vintage_performance = perf_server.get_vintage_performance.fn
get_calendar_performance_trends = perf_server.get_calendar_performance_trends.fn
get_current_cohort_snapshot = perf_server.get_current_cohort_snapshot.fn
create_credit_band_comparison_cohort_sql = cohort_server.create_credit_band_comparison_cohort_sql.fn

# Access validation and registry
_validate_parameters = perf_server._validate_parameters
METRIC_DEFINITIONS = perf_server.METRIC_DEFINITIONS


def test_metric_registry():
    """Test that metric registry is properly defined."""
    print("\n" + "="*80)
    print("TEST: Metric Registry Structure")
    print("="*80)
    
    assert len(METRIC_DEFINITIONS) == 6, f"Expected 6 metrics, found {len(METRIC_DEFINITIONS)}"
    
    required_metrics = [
        "writeoff_rate_per_open",
        "delinquency_rate", 
        "balance",
        "close_rate_per_open",
        "prepayment_rate",
        "utilization_rate"
    ]
    
    for metric in required_metrics:
        assert metric in METRIC_DEFINITIONS, f"Missing metric: {metric}"
        metric_def = METRIC_DEFINITIONS[metric]
        assert "name" in metric_def
        assert "unit" in metric_def
        assert "products" in metric_def
        assert "supports_dollar_basis" in metric_def
        assert "supports_cumulative" in metric_def
        print(f"✓ {metric}: {metric_def['name']} - {metric_def['products']}")
    
    print(f"\n✅ All 6 metrics properly defined")
    return True


def test_parameter_validation():
    """Test parameter validation logic."""
    print("\n" + "="*80)
    print("TEST: Parameter Validation")
    print("="*80)
    
    # Valid combinations
    valid_cases = [
        ("writeoff_rate_per_open", "card", "units", False),
        ("writeoff_rate_per_open", "card", "dollars", False),
        ("writeoff_rate_per_open", "card", "units", True),
        ("delinquency_rate", "mortgage", "units", False),
        ("balance", "card", "units", False),
        ("utilization_rate", "card", "units", False),
        ("prepayment_rate", "mortgage", "dollars", False),
    ]
    
    for metric, product, basis, cumulative in valid_cases:
        result = _validate_parameters(metric, product, basis, cumulative)
        assert result["valid"], f"Should be valid: {metric}, {product}, {basis}, cumulative={cumulative}"
        print(f"✓ Valid: {metric} | {product} | {basis} | cumulative={cumulative}")
    
    # Invalid combinations
    invalid_cases = [
        ("balance", "card", "dollars", False, "balance doesn't support dollar basis"),
        ("delinquency_rate", "card", "units", True, "delinquency_rate doesn't support cumulative"),
        ("utilization_rate", "mortgage", "units", False, "utilization_rate only for cards"),
        ("prepayment_rate", "card", "units", False, "prepayment_rate only for mortgages"),
        ("invalid_metric", "card", "units", False, "unknown metric"),
    ]
    
    for metric, product, basis, cumulative, reason in invalid_cases:
        result = _validate_parameters(metric, product, basis, cumulative)
        assert not result["valid"], f"Should be invalid: {reason}"
        print(f"✓ Invalid (expected): {reason}")
    
    print(f"\n✅ Parameter validation working correctly")
    return True


def test_tool_1_vintage_performance_cards():
    """Test get_vintage_performance with Ontario cards cohort."""
    print("\n" + "="*80)
    print("TEST: Tool 1 - Vintage Performance (Cards)")
    print("="*80)
    
    # First create Ontario cards cohort
    print("\nCreating Ontario cards cohort...")
    cohort_result = create_credit_band_comparison_cohort_sql(
        product_type="card",
        province="ON",
        credit_bands=[
            {"name": "Superprime", "min_bureau_score": 750, "max_bureau_score": 900},
            {"name": "Prime", "min_bureau_score": 650, "max_bureau_score": 749},
            {"name": "Subprime", "min_bureau_score": 300, "max_bureau_score": 649}
        ]
    )
    
    if "error" in cohort_result:
        print(f"❌ Failed to create cohort: {cohort_result['error']}")
        return False
    
    cohort_id = cohort_result["cohort_id"]
    print(f"✓ Created cohort: {cohort_id}")
    
    # Test 1: Writeoff rate (units, period)
    print("\n--- Test 1a: Writeoff Rate (Units, Period) ---")
    start = time.time()
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="writeoff_rate_per_open",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    elapsed = time.time() - start
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Query time: {elapsed:.3f}s")
    print(f"✓ Segments: {list(result['data'].keys())}")
    print(f"✓ Total accounts: {result['summary']['total_accounts']}")
    print(f"✓ Time periods: {result['summary']['time_periods']}")
    
    # Check data structure
    assert "Superprime" in result["data"], "Missing Superprime segment"
    superprime_data = result["data"]["Superprime"]
    assert len(superprime_data) > 0, "No MOB data for Superprime"
    print(f"✓ Superprime MOB data points: {len(superprime_data)}")
    
    # Test 2: Writeoff rate (dollars, period)
    print("\n--- Test 1b: Writeoff Rate (Dollars, Period) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="writeoff_rate_per_open",
        metric_basis="dollars",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Dollar-based writeoff rate calculated")
    
    # Test 3: Writeoff rate (units, cumulative)
    print("\n--- Test 1c: Writeoff Rate (Units, Cumulative) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="writeoff_rate_per_open",
        metric_basis="units",
        cumulative=True,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    assert result["cumulative"] == True
    print(f"✓ Cumulative writeoff rate calculated")
    
    # Test 4: Delinquency rate (units, period)
    print("\n--- Test 1d: Delinquency Rate (Units, Period) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="delinquency_rate",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Delinquency rate calculated")
    
    # Test 5: Balance (average)
    print("\n--- Test 1e: Average Balance ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="balance",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Average balance calculated")
    
    # Test 6: Utilization rate (cards only)
    print("\n--- Test 1f: Utilization Rate (Cards Only) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="utilization_rate",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Utilization rate calculated")
    
    # Test 7: Vintage quarter comparison
    print("\n--- Test 1g: Vintage Quarter Comparison ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="delinquency_rate",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="vintage_quarter"
    )
    
    assert "error" not in result
    print(f"✓ Vintage quarter comparison: {list(result['data'].keys())}")
    
    # Test 8: Both dimensions
    print("\n--- Test 1h: Segment AND Vintage Quarter ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="card",
        metric="delinquency_rate",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="both"
    )
    
    assert "error" not in result
    print(f"✓ Panel view with both dimensions")
    
    print(f"\n✅ Tool 1 (Vintage Performance - Cards): All 8 tests passed")
    return True


def test_tool_1_vintage_performance_mortgages():
    """Test get_vintage_performance with BC mortgages cohort."""
    print("\n" + "="*80)
    print("TEST: Tool 1 - Vintage Performance (Mortgages)")
    print("="*80)
    
    # Create BC mortgages cohort
    print("\nCreating BC mortgages cohort...")
    cohort_result = create_credit_band_comparison_cohort_sql(
        product_type="mortgage",
        province="BC",
        credit_bands=[
            {"name": "Superprime", "min_bureau_score": 750, "max_bureau_score": 900},
            {"name": "Prime", "min_bureau_score": 650, "max_bureau_score": 749},
            {"name": "Subprime", "min_bureau_score": 300, "max_bureau_score": 649}
        ]
    )
    
    if "error" in cohort_result:
        print(f"❌ Failed to create cohort: {cohort_result['error']}")
        return False
    
    cohort_id = cohort_result["cohort_id"]
    print(f"✓ Created cohort: {cohort_id}")
    
    # Test 1: Writeoff rate (mortgages)
    print("\n--- Test 1a: Writeoff Rate (Mortgages) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="writeoff_rate_per_open",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Total accounts: {result['summary']['total_accounts']}")
    
    # Test 2: Prepayment rate (mortgages only)
    print("\n--- Test 1b: Prepayment Rate (Mortgages Only) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="prepayment_rate",
        metric_basis="units",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Prepayment rate calculated")
    
    # Test 3: Prepayment rate (dollars)
    print("\n--- Test 1c: Prepayment Rate (Dollars) ---")
    result = get_vintage_performance(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="prepayment_rate",
        metric_basis="dollars",
        cumulative=False,
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Dollar-based prepayment rate calculated")
    
    print(f"\n✅ Tool 1 (Vintage Performance - Mortgages): All 3 tests passed")
    return True


def test_tool_2_calendar_trends_cards():
    """Test get_calendar_performance_trends with cards."""
    print("\n" + "="*80)
    print("TEST: Tool 2 - Calendar Performance Trends (Cards)")
    print("="*80)
    
    # Reuse Ontario cards cohort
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
    
    # Test 1: Delinquency rate calendar trends
    print("\n--- Test 2a: Delinquency Rate Calendar Trends ---")
    start = time.time()
    result = get_calendar_performance_trends(
        cohort_id=cohort_id,
        product_type="card",
        metric="delinquency_rate",
        metric_basis="units",
        comparison_dimension="segment"
    )
    elapsed = time.time() - start
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Query time: {elapsed:.3f}s")
    print(f"✓ Time dimension: {result['time_dimension']}")
    assert result["time_dimension"] == "calendar_month"
    assert result["cumulative"] == False
    print(f"✓ Calendar month trends generated")
    
    # Test 2: Balance trends
    print("\n--- Test 2b: Balance Calendar Trends ---")
    result = get_calendar_performance_trends(
        cohort_id=cohort_id,
        product_type="card",
        metric="balance",
        metric_basis="units",
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Balance calendar trends calculated")
    
    print(f"\n✅ Tool 2 (Calendar Trends - Cards): All 2 tests passed")
    return True


def test_tool_2_calendar_trends_mortgages():
    """Test get_calendar_performance_trends with mortgages."""
    print("\n" + "="*80)
    print("TEST: Tool 2 - Calendar Performance Trends (Mortgages)")
    print("="*80)
    
    # Create BC mortgages cohort
    cohort_result = create_credit_band_comparison_cohort_sql(
        product_type="mortgage",
        province="BC",
        credit_bands=[
            {"name": "Superprime", "min_bureau_score": 750, "max_bureau_score": 900},
            {"name": "Prime", "min_bureau_score": 650, "max_bureau_score": 749},
            {"name": "Subprime", "min_bureau_score": 300, "max_bureau_score": 649}
        ]
    )
    cohort_id = cohort_result["cohort_id"]
    
    # Test 1: Delinquency rate calendar trends (mortgages)
    print("\n--- Test 2a: Delinquency Rate Calendar Trends (Mortgages) ---")
    start = time.time()
    result = get_calendar_performance_trends(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="delinquency_rate",
        metric_basis="units",
        comparison_dimension="segment"
    )
    elapsed = time.time() - start
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Query time: {elapsed:.3f}s")
    print(f"✓ Time dimension: {result['time_dimension']}")
    assert result["time_dimension"] == "calendar_month"
    assert result["cumulative"] == False
    print(f"✓ Calendar month trends generated for mortgages")
    
    # Test 2: Writeoff rate calendar trends (mortgages)
    print("\n--- Test 2b: Writeoff Rate Calendar Trends (Mortgages) ---")
    result = get_calendar_performance_trends(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="writeoff_rate_per_open",
        metric_basis="units",
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Writeoff rate calendar trends calculated for mortgages")
    
    # Test 3: Balance trends (mortgages)
    print("\n--- Test 2c: Balance Calendar Trends (Mortgages) ---")
    result = get_calendar_performance_trends(
        cohort_id=cohort_id,
        product_type="mortgage",
        metric="balance",
        metric_basis="units",
        comparison_dimension="segment"
    )
    
    assert "error" not in result
    print(f"✓ Balance calendar trends calculated for mortgages")
    
    print(f"\n✅ Tool 2 (Calendar Trends - Mortgages): All 3 tests passed")
    return True


def test_tool_3_current_snapshot_cards():
    """Test get_current_cohort_snapshot with cards."""
    print("\n" + "="*80)
    print("TEST: Tool 3 - Current Cohort Snapshot (Cards)")
    print("="*80)
    
    # Reuse Ontario cards cohort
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
    
    # Test 1: Snapshot by segment
    print("\n--- Test 3a: Current Snapshot (By Segment) ---")
    start = time.time()
    result = get_current_cohort_snapshot(
        cohort_id=cohort_id,
        product_type="card",
        comparison_dimension="segment"
    )
    elapsed = time.time() - start
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Query time: {elapsed:.3f}s")
    print(f"✓ Snapshot date: {result['snapshot_date']}")
    print(f"✓ Segments: {list(result['data'].keys())}")
    
    # Check data structure
    superprime = result["data"]["Superprime"]
    required_fields = ["account_count", "total_balance", "avg_balance", 
                       "delinquency_rate_units", "delinquency_rate_dollars", 
                       "utilization_rate"]
    
    for field in required_fields:
        assert field in superprime, f"Missing field: {field}"
        print(f"✓ {field}: {superprime[field]}")
    
    # Test 2: Snapshot by vintage quarter
    print("\n--- Test 3b: Current Snapshot (By Vintage Quarter) ---")
    result = get_current_cohort_snapshot(
        cohort_id=cohort_id,
        product_type="card",
        comparison_dimension="vintage_quarter"
    )
    
    assert "error" not in result
    print(f"✓ Vintage quarter snapshot: {list(result['data'].keys())}")
    
    print(f"\n✅ Tool 3 (Current Snapshot - Cards): All 2 tests passed")
    return True


def test_tool_3_current_snapshot_mortgages():
    """Test get_current_cohort_snapshot with mortgages."""
    print("\n" + "="*80)
    print("TEST: Tool 3 - Current Snapshot (Mortgages)")
    print("="*80)
    
    # Create BC mortgages cohort
    cohort_result = create_credit_band_comparison_cohort_sql(
        product_type="mortgage",
        province="BC",
        credit_bands=[
            {"name": "Superprime", "min_bureau_score": 750, "max_bureau_score": 900},
            {"name": "Prime", "min_bureau_score": 650, "max_bureau_score": 749},
            {"name": "Subprime", "min_bureau_score": 300, "max_bureau_score": 649}
        ]
    )
    cohort_id = cohort_result["cohort_id"]
    
    # Test: Snapshot (mortgages don't have utilization_rate)
    print("\n--- Test 3a: Current Snapshot (Mortgages) ---")
    result = get_current_cohort_snapshot(
        cohort_id=cohort_id,
        product_type="mortgage",
        comparison_dimension="segment"
    )
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return False
    
    print(f"✓ Snapshot date: {result['snapshot_date']}")
    superprime = result["data"]["Superprime"]
    
    # Mortgages should NOT have utilization_rate
    assert "utilization_rate" not in superprime, "Mortgages shouldn't have utilization_rate"
    print(f"✓ Correctly excludes utilization_rate for mortgages")
    
    print(f"\n✅ Tool 3 (Current Snapshot - Mortgages): 1 test passed")
    return True


def run_all_tests():
    """Run complete test suite and generate summary."""
    print("\n" + "="*80)
    print("PERFORMANCE ANALYTICS SERVER - COMPREHENSIVE TEST SUITE")
    print("="*80)
    
    start_time = time.time()
    
    tests = [
        ("Metric Registry", test_metric_registry),
        ("Parameter Validation", test_parameter_validation),
        ("Tool 1: Vintage Performance (Cards)", test_tool_1_vintage_performance_cards),
        ("Tool 1: Vintage Performance (Mortgages)", test_tool_1_vintage_performance_mortgages),
        ("Tool 2: Calendar Trends (Cards)", test_tool_2_calendar_trends_cards),
        ("Tool 2: Calendar Trends (Mortgages)", test_tool_2_calendar_trends_mortgages),
        ("Tool 3: Current Snapshot (Cards)", test_tool_3_current_snapshot_cards),
        ("Tool 3: Current Snapshot (Mortgages)", test_tool_3_current_snapshot_mortgages),
    ]
    
    results = []
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            if success:
                results.append((test_name, "PASSED", None))
                passed += 1
            else:
                results.append((test_name, "FAILED", "Test returned False"))
                failed += 1
        except Exception as e:
            results.append((test_name, "FAILED", str(e)))
            failed += 1
            print(f"\n❌ {test_name} failed with exception: {e}")
    
    total_time = time.time() - start_time
    
    # Print summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"\nTotal Tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total Time: {total_time:.2f}s")
    print(f"\nSuccess Rate: {(passed/len(tests)*100):.1f}%")
    
    print("\n" + "-"*80)
    print("DETAILED RESULTS")
    print("-"*80)
    for test_name, status, error in results:
        status_icon = "✅" if status == "PASSED" else "❌"
        print(f"{status_icon} {test_name}: {status}")
        if error:
            print(f"   Error: {error}")
    
    return {
        "total": len(tests),
        "passed": passed,
        "failed": failed,
        "total_time": total_time,
        "results": results
    }


if __name__ == "__main__":
    summary = run_all_tests()
    
    # Exit with error code if any tests failed
    sys.exit(0 if summary["failed"] == 0 else 1)
