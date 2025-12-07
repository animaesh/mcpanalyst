"""
Test: Condo Mortgage Credit Band Analysis Workflow

This test analyzes CONDO mortgages (by property type) across credit bands.
Demonstrates filtering by property_type instead of province.
"""

import sys
sys.path.insert(0, 'servers')

from mortgage_origination_server import filter_mortgage_accounts, get_mortgage_origination_profile_by_cohort_segments
from mortgage_performance_server import get_mortgage_performance_profile_by_cohort_segments
from client_cohort_server import _create_comparison_cohort_internal

print("=" * 80)
print("CONDO MORTGAGE CREDIT BAND ANALYSIS")
print("Analyzing Condo Property Type Across Credit Bands")
print("=" * 80)

# ============================================================================
# STEP 1: Filter Condo mortgage accounts by credit band
# ============================================================================
print("\nSTEP 1: Filter Condo mortgage account IDs by credit band")
print("-" * 80)

# Get superprime condo accounts (bureau score 740+)
superprime_result = filter_mortgage_accounts.fn(
    property_type="Condo",
    min_bureau_score=740
)
superprime_account_ids = superprime_result['account_ids']

print(f"✓ Superprime Condos (740+):")
print(f"  • Account IDs found: {len(superprime_account_ids)}")
print(f"  • Sample IDs: {superprime_account_ids[:5]}")

# Get prime condo accounts (bureau score 660-739)
prime_result = filter_mortgage_accounts.fn(
    property_type="Condo",
    min_bureau_score=660,
    max_bureau_score=739
)
prime_account_ids = prime_result['account_ids']

print(f"\n✓ Prime Condos (660-739):")
print(f"  • Account IDs found: {len(prime_account_ids)}")
print(f"  • Sample IDs: {prime_account_ids[:5]}")

# Get subprime condo accounts (bureau score <660)
subprime_result = filter_mortgage_accounts.fn(
    property_type="Condo",
    max_bureau_score=659
)
subprime_account_ids = subprime_result['account_ids']

print(f"\n✓ Subprime Condos (<660):")
print(f"  • Account IDs found: {len(subprime_account_ids)}")
print(f"  • Sample IDs: {subprime_account_ids[:5]}")

total_condos = len(superprime_account_ids) + len(prime_account_ids) + len(subprime_account_ids)
print(f"\n✓ Total Condo mortgages: {total_condos}")

# ============================================================================
# STEP 2: Create comparison cohort with three segments
# ============================================================================
print("\n" + "=" * 80)
print("STEP 2: Create comparison cohort with credit band segments")
print("-" * 80)

segments = [
    {
        "segment_name": "Superprime (740+)",
        "account_ids": superprime_account_ids,
        "client_ids": [],
        "filters": {
            "property_type": "Condo",
            "product": "mortgage",
            "credit_band": "superprime",
            "min_bureau_score": 740
        }
    },
    {
        "segment_name": "Prime (660-739)",
        "account_ids": prime_account_ids,
        "client_ids": [],
        "filters": {
            "property_type": "Condo",
            "product": "mortgage",
            "credit_band": "prime",
            "min_bureau_score": 660,
            "max_bureau_score": 739
        }
    },
    {
        "segment_name": "Subprime (<660)",
        "account_ids": subprime_account_ids,
        "client_ids": [],
        "filters": {
            "property_type": "Condo",
            "product": "mortgage",
            "credit_band": "subprime",
            "max_bureau_score": 659
        }
    }
]

cohort_result = _create_comparison_cohort_internal(
    cohort_name="Condo Mortgage Credit Band Comparison",
    description="Compare Condo mortgage performance across superprime, prime, and subprime credit bands",
    segments=segments
)

if "error" in cohort_result:
    print(f"❌ Error: {cohort_result['error']}")
    sys.exit(1)

cohort_id = cohort_result['cohort_id']
print(f"✓ Comparison cohort created successfully!")
print(f"  • Cohort ID: {cohort_id}")
print(f"  • Name: {cohort_result['cohort_name']}")
print(f"  • Total Segments: {cohort_result['segment_count']}")
print(f"  • Total Accounts: {cohort_result['total_accounts']}")

# ============================================================================
# STEP 3: Analyze Origination Characteristics
# ============================================================================
print("\n" + "=" * 80)
print("STEP 3: Analyze Condo Origination Characteristics by Credit Band")
print("-" * 80)

orig_profile = get_mortgage_origination_profile_by_cohort_segments.fn(cohort_id=cohort_id)

if "error" in orig_profile:
    print(f"❌ Error: {orig_profile['error']}")
else:
    print(f"✓ {orig_profile['message']}")
    
    for segment in orig_profile['segments']:
        print(f"\n📊 {segment['segment_name']}:")
        print(f"  • Account Count: {segment['account_count']}")
        print(f"  • Avg Bureau Score: {segment['bureau_score_stats']['average']:.1f}")
        print(f"  • Avg DTI: {segment['dti_stats']['average']:.2%}")
        print(f"  • Avg Loan Amount: ${segment['loan_amount_stats']['average']:,.0f}")
        print(f"  • Avg LTV: {segment['ltv_stats']['average']:.1%}")
        print(f"  • Occupancy Distribution:")
        for occ, stats in segment['occupancy_distribution'].items():
            print(f"    - {occ}: {stats['count']} ({stats['percentage']}%)")
        print(f"  • Loan Purpose Distribution:")
        for purpose, stats in segment['loan_purpose_distribution'].items():
            print(f"    - {purpose}: {stats['count']} ({stats['percentage']}%)")
        print(f"  • First-time Buyers: {segment['first_time_buyer_percentage']}%")

# ============================================================================
# STEP 4: Analyze Performance Metrics
# ============================================================================
print("\n" + "=" * 80)
print("STEP 4: Analyze Condo Performance Metrics by Credit Band")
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
        print(f"\n📊 {segment['segment_name']}:")
        print(f"  • Account Count: {segment['account_count']}")
        print(f"  • Avg Current Balance: ${segment['balance_stats']['average']:,.0f}")
        print(f"  • Total Portfolio Balance: ${segment['balance_stats']['total']:,.0f}")
        print(f"  • 30+ DPD Rate: {segment['delinquency_rates']['dpd_30_plus']['rate']:.2f}%")
        print(f"  • 60+ DPD Rate: {segment['delinquency_rates']['dpd_60_plus']['rate']:.2f}%")
        print(f"  • 90+ DPD Rate: {segment['delinquency_rates']['dpd_90_plus']['rate']:.2f}%")
        print(f"  • Charge-off Rate: {segment['charge_off_rate']['rate']:.2f}%")
        print(f"  • Prepayment Rate: {segment['prepayment_stats']['prepayment_rate']:.2f}%")

# ============================================================================
# STEP 5: Summary Comparison Table
# ============================================================================
print("\n" + "=" * 80)
print("SUMMARY: Condo Mortgage Comparison Across Credit Bands")
print("=" * 80)

orig_segments = {s['segment_name']: s for s in orig_profile['segments']}

print("\n📊 ORIGINATION CHARACTERISTICS:")
print(f"{'Metric':<25} {'Superprime':<18} {'Prime':<18} {'Subprime':<18}")
print("-" * 79)
print(f"{'Account Count':<25} {orig_segments['Superprime (740+)']['account_count']:<18} {orig_segments['Prime (660-739)']['account_count']:<18} {orig_segments['Subprime (<660)']['account_count']:<18}")
print(f"{'Avg Bureau Score':<25} {orig_segments['Superprime (740+)']['bureau_score_stats']['average']:<18.0f} {orig_segments['Prime (660-739)']['bureau_score_stats']['average']:<18.0f} {orig_segments['Subprime (<660)']['bureau_score_stats']['average']:<18.0f}")
print(f"{'Avg DTI':<25} {orig_segments['Superprime (740+)']['dti_stats']['average']:<18.2%} {orig_segments['Prime (660-739)']['dti_stats']['average']:<18.2%} {orig_segments['Subprime (<660)']['dti_stats']['average']:<18.2%}")
print(f"{'Avg Loan Amount':<25} ${orig_segments['Superprime (740+)']['loan_amount_stats']['average']:>16,.0f} ${orig_segments['Prime (660-739)']['loan_amount_stats']['average']:>16,.0f} ${orig_segments['Subprime (<660)']['loan_amount_stats']['average']:>16,.0f}")
print(f"{'Avg LTV':<25} {orig_segments['Superprime (740+)']['ltv_stats']['average']:<18.1%} {orig_segments['Prime (660-739)']['ltv_stats']['average']:<18.1%} {orig_segments['Subprime (<660)']['ltv_stats']['average']:<18.1%}")
print(f"{'First-time Buyers':<25} {orig_segments['Superprime (740+)']['first_time_buyer_percentage']:<18.1f}% {orig_segments['Prime (660-739)']['first_time_buyer_percentage']:<18.1f}% {orig_segments['Subprime (<660)']['first_time_buyer_percentage']:<18.1f}%")

if perf_segments:
    print("\n📊 PERFORMANCE METRICS:")
    print(f"{'Metric':<25} {'Superprime':<18} {'Prime':<18} {'Subprime':<18}")
    print("-" * 79)
    print(f"{'Avg Balance':<25} ${perf_segments['Superprime (740+)']['balance_stats']['average']:>16,.0f} ${perf_segments['Prime (660-739)']['balance_stats']['average']:>16,.0f} ${perf_segments['Subprime (<660)']['balance_stats']['average']:>16,.0f}")
    print(f"{'30+ DPD Rate':<25} {perf_segments['Superprime (740+)']['delinquency_rates']['dpd_30_plus']['rate']:<18.2f}% {perf_segments['Prime (660-739)']['delinquency_rates']['dpd_30_plus']['rate']:<18.2f}% {perf_segments['Subprime (<660)']['delinquency_rates']['dpd_30_plus']['rate']:<18.2f}%")
    print(f"{'Charge-off Rate':<25} {perf_segments['Superprime (740+)']['charge_off_rate']['rate']:<18.2f}% {perf_segments['Prime (660-739)']['charge_off_rate']['rate']:<18.2f}% {perf_segments['Subprime (<660)']['charge_off_rate']['rate']:<18.2f}%")
    print(f"{'Prepayment Rate':<25} {perf_segments['Superprime (740+)']['prepayment_stats']['prepayment_rate']:<18.2f}% {perf_segments['Prime (660-739)']['prepayment_stats']['prepayment_rate']:<18.2f}% {perf_segments['Subprime (<660)']['prepayment_stats']['prepayment_rate']:<18.2f}%")

# ============================================================================
# Key Insights
# ============================================================================
print("\n" + "=" * 80)
print("KEY INSIGHTS: Condo Mortgages vs Overall Portfolio")
print("=" * 80)

# Compare to overall portfolio averages
print("\n🔍 Notable Findings:")
print(f"  • Total Condo mortgages analyzed: {total_condos}")
print(f"  • Credit band distribution:")
print(f"    - Superprime: {len(superprime_account_ids)} ({len(superprime_account_ids)/total_condos*100:.1f}%)")
print(f"    - Prime: {len(prime_account_ids)} ({len(prime_account_ids)/total_condos*100:.1f}%)")
print(f"    - Subprime: {len(subprime_account_ids)} ({len(subprime_account_ids)/total_condos*100:.1f}%)")

if perf_segments:
    # Delinquency comparison
    super_dpd = perf_segments['Superprime (740+)']['delinquency_rates']['dpd_30_plus']['rate']
    prime_dpd = perf_segments['Prime (660-739)']['delinquency_rates']['dpd_30_plus']['rate']
    sub_dpd = perf_segments['Subprime (<660)']['delinquency_rates']['dpd_30_plus']['rate']
    
    print(f"\n  • Delinquency pattern (30+ DPD):")
    print(f"    - Superprime: {super_dpd:.2f}%")
    print(f"    - Prime: {prime_dpd:.2f}%")
    print(f"    - Subprime: {sub_dpd:.2f}%")
    print(f"    - Risk gradient: {sub_dpd - super_dpd:.2f} percentage points from best to worst")

print("\n" + "=" * 80)
print("✓ CONDO MORTGAGE ANALYSIS COMPLETE!")
print("=" * 80)
print("\nThis analysis demonstrates:")
print("1. ✓ Filtering by property_type (Condo) instead of province")
print("2. ✓ Credit band segmentation within property type")
print("3. ✓ Bulk profiling of origination characteristics")
print("4. ✓ Bulk profiling of performance metrics")
print("5. ✓ Comparative analysis across segments")
