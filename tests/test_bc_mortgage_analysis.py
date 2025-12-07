"""
Test: BC Mortgage Credit Band Analysis Workflow

This test simulates the exact user workflow:
1. Filter BC mortgage accounts by credit band (superprime, prime, subprime)
2. Create a comparison cohort with these three segments
3. Retrieve segment data
4. Analyze and compare performance metrics across segments:
   - Average mortgage balance
   - Average origination bureau score
   - Average origination DTI
   - Account count per segment
"""

import sys
sys.path.insert(0, 'servers')

from mortgage_origination_server import filter_mortgage_accounts
from client_cohort_server import _create_comparison_cohort_internal, _get_cohort_segments_internal
from mortgage_origination_server import load_mortgage_originations
from mortgage_performance_server import load_mortgage_performance

print("=" * 80)
print("BC MORTGAGE CREDIT BAND ANALYSIS")
print("Workflow: Filter → Create Cohort → Analyze Performance")
print("=" * 80)

# ============================================================================
# STEP 1: Filter BC mortgage accounts by credit band
# ============================================================================
print("\nSTEP 1: Filter BC mortgage account IDs by credit band")
print("-" * 80)

# Get superprime accounts (bureau score 740+)
superprime_result = filter_mortgage_accounts.fn(
    province="BC",
    min_bureau_score=740
)
superprime_account_ids = superprime_result['account_ids']

print(f"✓ Superprime (740+):")
print(f"  • Account IDs found: {len(superprime_account_ids)}")
print(f"  • Sample IDs: {superprime_account_ids[:5]}")

# Get prime accounts (bureau score 660-739)
prime_result = filter_mortgage_accounts.fn(
    province="BC",
    min_bureau_score=660,
    max_bureau_score=739
)
prime_account_ids = prime_result['account_ids']

print(f"\n✓ Prime (660-739):")
print(f"  • Account IDs found: {len(prime_account_ids)}")
print(f"  • Sample IDs: {prime_account_ids[:5]}")

# Get subprime accounts (bureau score <660)
subprime_result = filter_mortgage_accounts.fn(
    province="BC",
    max_bureau_score=659
)
subprime_account_ids = subprime_result['account_ids']

print(f"\n✓ Subprime (<660):")
print(f"  • Account IDs found: {len(subprime_account_ids)}")
print(f"  • Sample IDs: {subprime_account_ids[:5]}")

print(f"\n✓ Total BC mortgages: {len(superprime_account_ids) + len(prime_account_ids) + len(subprime_account_ids)}")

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
            "province": "BC",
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
            "province": "BC",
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
            "province": "BC",
            "product": "mortgage",
            "credit_band": "subprime",
            "max_bureau_score": 659
        }
    }
]

cohort_result = _create_comparison_cohort_internal(
    cohort_name="BC Mortgage Credit Band Comparison",
    description="Compare BC mortgage performance across superprime, prime, and subprime credit bands",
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
# STEP 3: Retrieve segments for analysis
# ============================================================================
print("\n" + "=" * 80)
print("STEP 3: Retrieve segment data for analysis")
print("-" * 80)

segments_data = _get_cohort_segments_internal(cohort_id)

if "error" in segments_data:
    print(f"❌ Error: {segments_data['error']}")
    sys.exit(1)

print(f"✓ Segments retrieved: {len(segments_data['segments'])} segments")

# ============================================================================
# STEP 4: Analyze and compare performance metrics
# ============================================================================
print("\n" + "=" * 80)
print("STEP 4: Compare Performance Metrics Across Credit Bands")
print("-" * 80)

# Load all mortgage origination and performance data
all_originations = load_mortgage_originations()
all_performance = load_mortgage_performance()

# Create lookup dictionaries
origination_by_account = {m['account_id']: m for m in all_originations}
performance_by_account = {}
for perf in all_performance:
    account_id = perf['account_id']
    if account_id not in performance_by_account:
        performance_by_account[account_id] = []
    performance_by_account[account_id].append(perf)

# Analyze each segment
print("\n📊 COMPARATIVE ANALYSIS RESULTS:")
print("=" * 80)

analysis_results = []

for segment in segments_data['segments']:
    segment_name = segment['segment_name']
    account_ids = segment['account_ids']
    
    # Get origination data for this segment
    segment_originations = [origination_by_account[aid] for aid in account_ids if aid in origination_by_account]
    
    # Get latest performance snapshot for each account
    latest_balances = []
    for aid in account_ids:
        if aid in performance_by_account:
            # Get most recent snapshot
            snapshots = performance_by_account[aid]
            if snapshots:
                latest = max(snapshots, key=lambda x: x['snapshot_date'])
                latest_balances.append(float(latest['current_balance']))
    
    # Calculate metrics
    account_count = len(account_ids)
    avg_balance = sum(latest_balances) / len(latest_balances) if latest_balances else 0
    avg_bureau_score = sum(int(m['origination_bureau_score']) for m in segment_originations) / len(segment_originations) if segment_originations else 0
    avg_dti = sum(float(m['origination_dti']) for m in segment_originations) / len(segment_originations) if segment_originations else 0
    
    analysis_results.append({
        'segment': segment_name,
        'account_count': account_count,
        'avg_balance': avg_balance,
        'avg_bureau_score': avg_bureau_score,
        'avg_dti': avg_dti
    })
    
    print(f"\n{segment_name}:")
    print(f"  • Account Count: {account_count:,}")
    print(f"  • Average Current Balance: ${avg_balance:,.2f}")
    print(f"  • Average Origination Bureau Score: {avg_bureau_score:.0f}")
    print(f"  • Average Origination DTI: {avg_dti:.2%}")
    print(f"  • Sample Account IDs: {account_ids[:5]}")

# ============================================================================
# STEP 5: Summary and Key Insights
# ============================================================================
print("\n" + "=" * 80)
print("SUMMARY: Key Insights from Analysis")
print("=" * 80)

# Compare metrics across segments
print("\n📈 Balance Comparison:")
max_balance_segment = max(analysis_results, key=lambda x: x['avg_balance'])
min_balance_segment = min(analysis_results, key=lambda x: x['avg_balance'])
print(f"  • Highest avg balance: {max_balance_segment['segment']} (${max_balance_segment['avg_balance']:,.2f})")
print(f"  • Lowest avg balance: {min_balance_segment['segment']} (${min_balance_segment['avg_balance']:,.2f})")
balance_diff = max_balance_segment['avg_balance'] - min_balance_segment['avg_balance']
balance_diff_pct = (balance_diff / min_balance_segment['avg_balance']) * 100
print(f"  • Difference: ${balance_diff:,.2f} ({balance_diff_pct:.1f}%)")

print("\n📊 Credit Quality:")
for result in analysis_results:
    print(f"  • {result['segment']}: Bureau Score {result['avg_bureau_score']:.0f}, DTI {result['avg_dti']:.2%}")

print("\n📉 DTI Comparison:")
max_dti_segment = max(analysis_results, key=lambda x: x['avg_dti'])
min_dti_segment = min(analysis_results, key=lambda x: x['avg_dti'])
print(f"  • Highest avg DTI: {max_dti_segment['segment']} ({max_dti_segment['avg_dti']:.2%})")
print(f"  • Lowest avg DTI: {min_dti_segment['segment']} ({min_dti_segment['avg_dti']:.2%})")

print("\n" + "=" * 80)
print("✓ ANALYSIS COMPLETE!")
print("=" * 80)
print("\nWorkflow successfully demonstrated:")
print("1. ✓ Filtered BC mortgage accounts by credit band")
print("2. ✓ Created comparison cohort with 3 segments")
print("3. ✓ Retrieved segment data")
print("4. ✓ Analyzed and compared performance metrics")
print("\nThis cohort is now available for further analysis in Claude Desktop!")
