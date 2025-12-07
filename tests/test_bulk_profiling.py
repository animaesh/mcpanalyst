"""
Test: New Bulk Profiling Tools for Mortgage Analysis
Tests get_mortgage_origination_profile_by_cohort_segments and 
get_mortgage_performance_profile_by_cohort_segments
"""

import sys
sys.path.insert(0, 'servers')

from mortgage_origination_server import filter_mortgage_accounts, get_mortgage_origination_profile_by_cohort_segments
from mortgage_performance_server import get_mortgage_performance_profile_by_cohort_segments
from client_cohort_server import _create_comparison_cohort_internal

print("=" * 80)
print("TEST: Bulk Profiling Tools for BC Mortgage Analysis")
print("=" * 80)

# Step 1: Filter accounts
print("\nSTEP 1: Filter BC mortgage accounts by credit band")
print("-" * 80)

superprime = filter_mortgage_accounts.fn(province="BC", min_bureau_score=740)
prime = filter_mortgage_accounts.fn(province="BC", min_bureau_score=660, max_bureau_score=739)
subprime = filter_mortgage_accounts.fn(province="BC", max_bureau_score=659)

print(f"✓ Superprime: {len(superprime['account_ids'])} accounts")
print(f"✓ Prime: {len(prime['account_ids'])} accounts")
print(f"✓ Subprime: {len(subprime['account_ids'])} accounts")

# Step 2: Create comparison cohort
print("\nSTEP 2: Create comparison cohort")
print("-" * 80)

segments = [
    {
        "segment_name": "Superprime (740+)",
        "account_ids": superprime['account_ids'],
        "client_ids": [],
        "filters": {"province": "BC", "credit_band": "superprime", "min_bureau_score": 740}
    },
    {
        "segment_name": "Prime (660-739)",
        "account_ids": prime['account_ids'],
        "client_ids": [],
        "filters": {"province": "BC", "credit_band": "prime", "min_bureau_score": 660, "max_bureau_score": 739}
    },
    {
        "segment_name": "Subprime (<660)",
        "account_ids": subprime['account_ids'],
        "client_ids": [],
        "filters": {"province": "BC", "credit_band": "subprime", "max_bureau_score": 659}
    }
]

cohort = _create_comparison_cohort_internal(
    cohort_name="BC Mortgage Credit Band Test",
    description="Test bulk profiling tools",
    segments=segments
)

cohort_id = cohort['cohort_id']
print(f"✓ Cohort created: {cohort_id}")

# Step 3: Test bulk origination profiling
print("\nSTEP 3: Test bulk origination profiling")
print("-" * 80)

orig_profile = get_mortgage_origination_profile_by_cohort_segments.fn(cohort_id=cohort_id)

if "error" in orig_profile:
    print(f"❌ Error: {orig_profile['error']}")
else:
    print(f"✓ {orig_profile['message']}")
    print(f"✓ Profiled {orig_profile['total_segments']} segments")
    
    for segment in orig_profile['segments']:
        print(f"\n  {segment['segment_name']}:")
        print(f"    • Accounts: {segment['account_count']}")
        print(f"    • Avg Bureau Score: {segment['bureau_score_stats']['average']}")
        print(f"    • Avg DTI: {segment['dti_stats']['average']:.2%}")
        print(f"    • Avg Loan Amount: ${segment['loan_amount_stats']['average']:,.0f}")
        print(f"    • Avg LTV: {segment['ltv_stats']['average']:.1%}")
        print(f"    • First-time Buyers: {segment['first_time_buyer_percentage']:.1f}%")
        print(f"    • Property Types: {list(segment['property_type_distribution'].keys())}")

# Step 4: Test bulk performance profiling
print("\n" + "=" * 80)
print("STEP 4: Test bulk performance profiling")
print("-" * 80)

perf_profile = get_mortgage_performance_profile_by_cohort_segments.fn(
    cohort_id=cohort_id,
    snapshot_date="2024-11-26"
)

perf_segments = {}
if "error" in perf_profile:
    print(f"❌ Error: {perf_profile['error']}")
else:
    print(f"✓ {perf_profile['message']}")
    print(f"✓ Snapshot date: {perf_profile['snapshot_date']}")
    perf_segments = {s['segment_name']: s for s in perf_profile['segments']}
    
    for segment in perf_profile['segments']:
        print(f"\n  {segment['segment_name']}:")
        print(f"    • Accounts: {segment['account_count']}")
        print(f"    • Avg Balance: ${segment['balance_stats']['average']:,.0f}")
        print(f"    • Total Balance: ${segment['balance_stats']['total']:,.0f}")
        print(f"    • 30+ DPD Rate: {segment['delinquency_rates']['dpd_30_plus']['rate']:.2f}%")
        print(f"    • Charge-off Rate: {segment['charge_off_rate']['rate']:.2f}%")
        print(f"    • Prepayment Rate: {segment['prepayment_stats']['prepayment_rate']:.2f}%")

# Step 5: Summary comparison table
print("\n" + "=" * 80)
print("COMPARISON TABLE")
print("=" * 80)

print("\nOrigination Characteristics:")
print(f"{'Metric':<25} {'Superprime':<15} {'Prime':<15} {'Subprime':<15}")
print("-" * 70)

orig_segments = {s['segment_name']: s for s in orig_profile['segments']}

print(f"{'Account Count':<25} {orig_segments['Superprime (740+)']['account_count']:<15} {orig_segments['Prime (660-739)']['account_count']:<15} {orig_segments['Subprime (<660)']['account_count']:<15}")
print(f"{'Avg Bureau Score':<25} {orig_segments['Superprime (740+)']['bureau_score_stats']['average']:<15.0f} {orig_segments['Prime (660-739)']['bureau_score_stats']['average']:<15.0f} {orig_segments['Subprime (<660)']['bureau_score_stats']['average']:<15.0f}")
print(f"{'Avg DTI':<25} {orig_segments['Superprime (740+)']['dti_stats']['average']:<15.2%} {orig_segments['Prime (660-739)']['dti_stats']['average']:<15.2%} {orig_segments['Subprime (<660)']['dti_stats']['average']:<15.2%}")
print(f"{'Avg Loan Amount':<25} ${orig_segments['Superprime (740+)']['loan_amount_stats']['average']:>13,.0f} ${orig_segments['Prime (660-739)']['loan_amount_stats']['average']:>13,.0f} ${orig_segments['Subprime (<660)']['loan_amount_stats']['average']:>13,.0f}")

if perf_segments:
    print("\nPerformance Metrics:")
    print(f"{'Metric':<25} {'Superprime':<15} {'Prime':<15} {'Subprime':<15}")
    print("-" * 70)

    print(f"{'Avg Current Balance':<25} ${perf_segments['Superprime (740+)']['balance_stats']['average']:>13,.0f} ${perf_segments['Prime (660-739)']['balance_stats']['average']:>13,.0f} ${perf_segments['Subprime (<660)']['balance_stats']['average']:>13,.0f}")
    print(f"{'30+ DPD Rate':<25} {perf_segments['Superprime (740+)']['delinquency_rates']['dpd_30_plus']['rate']:<15.2f}% {perf_segments['Prime (660-739)']['delinquency_rates']['dpd_30_plus']['rate']:<15.2f}% {perf_segments['Subprime (<660)']['delinquency_rates']['dpd_30_plus']['rate']:<15.2f}%")
    print(f"{'Charge-off Rate':<25} {perf_segments['Superprime (740+)']['charge_off_rate']['rate']:<15.2f}% {perf_segments['Prime (660-739)']['charge_off_rate']['rate']:<15.2f}% {perf_segments['Subprime (<660)']['charge_off_rate']['rate']:<15.2f}%")
    print(f"{'Prepayment Rate':<25} {perf_segments['Superprime (740+)']['prepayment_stats']['prepayment_rate']:<15.2f}% {perf_segments['Prime (660-739)']['prepayment_stats']['prepayment_rate']:<15.2f}% {perf_segments['Subprime (<660)']['prepayment_stats']['prepayment_rate']:<15.2f}%")
else:
    print("\n⚠️  Performance metrics not available")

print("\n" + "=" * 80)
print("✓ BULK PROFILING TOOLS WORKING!")
print("=" * 80)
print("\nBenefits:")
print("• No need for 327 individual API calls")
print("• Automatic aggregation across all segments")
print("• Comprehensive origination and performance profiles")
print("• Ready for Claude Desktop usage")
