"""
Test: Ontario Credit Card Credit Band Analysis

This test demonstrates the complete workflow for analyzing Ontario credit cards
across credit bands (superprime, prime, subprime) using the MCP analyst toolkit.

Workflow:
1. Filter card account IDs by province (Ontario) and credit band
2. Create a comparison cohort with credit band segments
3. Analyze card origination characteristics by credit band
4. Analyze card performance metrics by credit band
5. Display comparison tables and key insights

Credit Bands:
- Superprime: Bureau score 740+
- Prime: Bureau score 660-739
- Subprime: Bureau score <660
"""

import sys
import os

# Add the servers directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'servers'))

from card_origination_server import filter_card_accounts
from card_performance_server import get_card_performance_profile_by_cohort_segments
from client_cohort_server import _create_comparison_cohort_internal
from card_origination_server import get_card_origination_profile_for_comparison_cohort


def print_header(title, subtitle=""):
    """Print a formatted section header"""
    print("\n" + "="*80)
    print(title)
    if subtitle:
        print(subtitle)
    print("="*80 + "\n")


def print_step(step_num, title):
    """Print a formatted step header"""
    print(f"\nSTEP {step_num}: {title}")
    print("-"*80)


def main():
    print_header(
        "ONTARIO CREDIT CARD CREDIT BAND ANALYSIS",
        "Analyzing Ontario Credit Cards Across Credit Bands"
    )
    
    # Step 1: Filter card accounts by province (Ontario) and credit band
    print_step(1, "Filter Ontario card account IDs by credit band")
    
    # Superprime: Bureau score 740+
    superprime_result = filter_card_accounts.fn(
        province="ON",
        min_bureau_score=740
    )
    superprime_ids = superprime_result['account_ids']
    print(f"✓ Superprime Cards (740+):")
    print(f"  • Account IDs found: {len(superprime_ids)}")
    print(f"  • Sample IDs: {superprime_ids[:5]}")
    
    # Prime: Bureau score 660-739
    prime_result = filter_card_accounts.fn(
        province="ON",
        min_bureau_score=660,
        max_bureau_score=739
    )
    prime_ids = prime_result['account_ids']
    print(f"\n✓ Prime Cards (660-739):")
    print(f"  • Account IDs found: {len(prime_ids)}")
    print(f"  • Sample IDs: {prime_ids[:5]}")
    
    # Subprime: Bureau score <660
    subprime_result = filter_card_accounts.fn(
        province="ON",
        max_bureau_score=659
    )
    subprime_ids = subprime_result['account_ids']
    print(f"\n✓ Subprime Cards (<660):")
    print(f"  • Account IDs found: {len(subprime_ids)}")
    print(f"  • Sample IDs: {subprime_ids[:5]}")
    
    total_cards = len(superprime_ids) + len(prime_ids) + len(subprime_ids)
    print(f"\n✓ Total Ontario credit cards: {total_cards}")
    
    # Step 2: Create comparison cohort
    print_step(2, "Create comparison cohort with credit band segments")
    
    segments = [
        {
            "segment_name": "Superprime (740+)",
            "client_ids": [],  # Will be populated from account_ids
            "account_ids": superprime_ids
        },
        {
            "segment_name": "Prime (660-739)",
            "client_ids": [],
            "account_ids": prime_ids
        },
        {
            "segment_name": "Subprime (<660)",
            "client_ids": [],
            "account_ids": subprime_ids
        }
    ]
    
    result = _create_comparison_cohort_internal(
        cohort_name="Ontario Credit Card Credit Band Comparison",
        description="Comparing credit card performance across credit bands in Ontario",
        segments=segments
    )
    
    cohort_id = result['cohort_id']
    
    print(f"✓ Comparison cohort created successfully!")
    print(f"  • Cohort ID: {cohort_id}")
    print(f"  • Name: {result['cohort_name']}")
    print(f"  • Total Segments: {result['segment_count']}")
    print(f"  • Total Accounts: {result['total_accounts']}")
    
    # Step 3: Analyze origination characteristics
    print_step(3, "Analyze Card Origination Characteristics by Credit Band")
    
    orig_profiles = get_card_origination_profile_for_comparison_cohort.fn(cohort_id)
    
    total_accounts = sum(seg['account_count'] for seg in orig_profiles['segments'])
    print(f"✓ Profiled {total_accounts} card originations across {len(orig_profiles['segments'])} segments\n")
    
    for segment in orig_profiles['segments']:
        print(f"📊 {segment['segment_name']}:")
        print(f"  • Account Count: {segment['account_count']}")
        print(f"  • Avg Bureau Score: {segment['bureau_score']['avg']:.1f}")
        print(f"  • Avg DTI: {segment['dti']['avg']:.2f}%")
        print(f"  • Avg Credit Limit: ${segment['credit_limit']['avg']:,.0f}")
        print(f"  • Avg APR: {segment['apr']['avg']:.2f}%")
        
        # Card type distribution
        if segment['card_type_distribution']:
            print(f"  • Card Type Distribution:")
            for card_type, count in sorted(segment['card_type_distribution'].items(), key=lambda x: x[1], reverse=True):
                pct = (count / segment['account_count']) * 100
                print(f"    - {card_type}: {count} ({pct:.1f}%)")
        
        # Promotional rate distribution
        if segment['promotional_rate_distribution']:
            print(f"  • Promotional Rate Distribution:")
            for has_promo, count in segment['promotional_rate_distribution'].items():
                pct = (count / segment['account_count']) * 100
                print(f"    - {has_promo}: {count} ({pct:.1f}%)")
        
        print()
    
    # Step 4: Analyze performance metrics
    print_step(4, "Analyze Card Performance Metrics by Credit Band")
    
    # Use the latest snapshot date
    snapshot_date = "2024-11-26"
    perf_profiles = get_card_performance_profile_by_cohort_segments.fn(cohort_id, snapshot_date)
    
    total_perf_accounts = sum(seg['account_count'] for seg in perf_profiles['segments'])
    print(f"✓ Profiled {total_perf_accounts} card performance snapshots across {len(perf_profiles['segments'])} segments")
    print(f"✓ Snapshot date: {snapshot_date}\n")
    
    for segment in perf_profiles['segments']:
        print(f"📊 {segment['segment_name']}:")
        print(f"  • Account Count: {segment['account_count']}")
        print(f"  • Avg Current Balance: ${segment['balance']['avg']:,.0f}")
        print(f"  • Total Portfolio Balance: ${segment['balance']['total']:,.0f}")
        print(f"  • Avg Utilization: {segment['utilization']['avg']:.1f}%")
        print(f"  • 30+ DPD Rate: {segment['delinquency_rate_30plus']:.2f}%")
        print(f"  • 60+ DPD Rate: {segment['delinquency_rate_60plus']:.2f}%")
        print(f"  • 90+ DPD Rate: {segment['delinquency_rate_90plus']:.2f}%")
        print(f"  • Charge-off Rate: {segment['charge_off_rate']:.2f}%")
        print(f"  • Avg Payment Rate: {segment['payment_rate']['avg']:.2f}%")
        print()
    
    # Step 5: Display comparison tables
    print_header("SUMMARY: Ontario Credit Card Comparison Across Credit Bands")
    
    print("\n📊 ORIGINATION CHARACTERISTICS:")
    print(f"{'Metric':<25} {'Superprime':<18} {'Prime':<18} {'Subprime':<18}")
    print("-"*79)
    
    superprime_orig = orig_profiles['segments'][0]
    prime_orig = orig_profiles['segments'][1]
    subprime_orig = orig_profiles['segments'][2]
    
    print(f"{'Account Count':<25} {superprime_orig['account_count']:<18} {prime_orig['account_count']:<18} {subprime_orig['account_count']:<18}")
    print(f"{'Avg Bureau Score':<25} {superprime_orig['bureau_score']['avg']:<18.0f} {prime_orig['bureau_score']['avg']:<18.0f} {subprime_orig['bureau_score']['avg']:<18.0f}")
    print(f"{'Avg DTI':<25} {superprime_orig['dti']['avg']:<17.2f}% {prime_orig['dti']['avg']:<17.2f}% {subprime_orig['dti']['avg']:<17.2f}%")
    print(f"{'Avg Credit Limit':<25} ${superprime_orig['credit_limit']['avg']:>16,.0f} ${prime_orig['credit_limit']['avg']:>16,.0f} ${subprime_orig['credit_limit']['avg']:>16,.0f}")
    print(f"{'Avg APR':<25} {superprime_orig['apr']['avg']:<17.2f}% {prime_orig['apr']['avg']:<17.2f}% {subprime_orig['apr']['avg']:<17.2f}%")
    
    print("\n📊 PERFORMANCE METRICS:")
    print(f"{'Metric':<25} {'Superprime':<18} {'Prime':<18} {'Subprime':<18}")
    print("-"*79)
    
    superprime_perf = perf_profiles['segments'][0]
    prime_perf = perf_profiles['segments'][1]
    subprime_perf = perf_profiles['segments'][2]
    
    print(f"{'Avg Balance':<25} ${superprime_perf['balance']['avg']:>16,.0f} ${prime_perf['balance']['avg']:>16,.0f} ${subprime_perf['balance']['avg']:>16,.0f}")
    print(f"{'Avg Utilization':<25} {superprime_perf['utilization']['avg']:<17.1f}% {prime_perf['utilization']['avg']:<17.1f}% {subprime_perf['utilization']['avg']:<17.1f}%")
    print(f"{'30+ DPD Rate':<25} {superprime_perf['delinquency_rate_30plus']:<17.2f}% {prime_perf['delinquency_rate_30plus']:<17.2f}% {subprime_perf['delinquency_rate_90plus']:<17.2f}%")
    print(f"{'Charge-off Rate':<25} {superprime_perf['charge_off_rate']:<17.2f}% {prime_perf['charge_off_rate']:<17.2f}% {subprime_perf['charge_off_rate']:<17.2f}%")
    print(f"{'Avg Payment Rate':<25} {superprime_perf['payment_rate']['avg']:<17.2f}% {prime_perf['payment_rate']['avg']:<17.2f}% {subprime_perf['payment_rate']['avg']:<17.2f}%")
    
    # Key insights
    print_header("KEY INSIGHTS: Ontario Credit Cards vs Overall Portfolio")
    
    print("\n🔍 Notable Findings:")
    print(f"  • Total Ontario credit cards analyzed: {total_cards}")
    print(f"  • Credit band distribution:")
    print(f"    - Superprime: {len(superprime_ids)} ({len(superprime_ids)/total_cards*100:.1f}%)")
    print(f"    - Prime: {len(prime_ids)} ({len(prime_ids)/total_cards*100:.1f}%)")
    print(f"    - Subprime: {len(subprime_ids)} ({len(subprime_ids)/total_cards*100:.1f}%)")
    
    print(f"\n  • Delinquency pattern (30+ DPD):")
    print(f"    - Superprime: {superprime_perf['delinquency_rate_30plus']:.2f}%")
    print(f"    - Prime: {prime_perf['delinquency_rate_30plus']:.2f}%")
    print(f"    - Subprime: {subprime_perf['delinquency_rate_30plus']:.2f}%")
    risk_gradient = subprime_perf['delinquency_rate_30plus'] - superprime_perf['delinquency_rate_30plus']
    print(f"    - Risk gradient: {risk_gradient:+.2f} percentage points from best to worst")
    
    print(f"\n  • Credit utilization pattern:")
    print(f"    - Superprime: {superprime_perf['utilization']['avg']:.1f}%")
    print(f"    - Prime: {prime_perf['utilization']['avg']:.1f}%")
    print(f"    - Subprime: {subprime_perf['utilization']['avg']:.1f}%")
    
    print_header("✓ ONTARIO CREDIT CARD ANALYSIS COMPLETE!")
    
    print("\nThis analysis demonstrates:")
    print("1. ✓ Filtering by province (Ontario) for credit cards")
    print("2. ✓ Credit band segmentation for card portfolios")
    print("3. ✓ Bulk profiling of card origination characteristics")
    print("4. ✓ Bulk profiling of card performance metrics")
    print("5. ✓ Comparative analysis across credit segments")


if __name__ == "__main__":
    main()
