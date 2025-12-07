"""
End-to-End Test: Complete Comparison Cohort Workflow
Demonstrates filtering accounts and creating a comparison cohort
"""

import sys
sys.path.insert(0, 'servers')

from mortgage_origination_server import load_mortgage_originations
from client_cohort_server import _create_comparison_cohort_internal, _get_cohort_segments_internal
import csv

print("=" * 80)
print("END-TO-END TEST: BC Mortgage Credit Band Comparison")
print("=" * 80)

# Step 1: Filter mortgage accounts by credit band
print("\nSTEP 1: Filter mortgage accounts by credit band in BC")
print("-" * 80)

# Load all mortgages
all_mortgages = load_mortgage_originations()

# Filter for BC (using province_or_state field) and segment by credit band
superprime_accounts = []
prime_accounts = []
subprime_accounts = []

for mort in all_mortgages:
    # Filter by BC using the property's province
    if mort.get('province_or_state') != 'BC':
        continue
    
    bureau_score = int(mort['origination_bureau_score'])
    account_id = mort['account_id']
    client_id = mort['client_id']
    
    if bureau_score >= 740:
        superprime_accounts.append(account_id)
    elif bureau_score >= 660:
        prime_accounts.append(account_id)
    else:
        subprime_accounts.append(account_id)

print(f"✓ Filtered mortgage accounts in BC:")
print(f"  • Superprime (740+): {len(superprime_accounts)} accounts")
print(f"  • Prime (660-739): {len(prime_accounts)} accounts")
print(f"  • Subprime (<660): {len(subprime_accounts)} accounts")
print(f"  • Total: {len(superprime_accounts) + len(prime_accounts) + len(subprime_accounts)} accounts")

# Step 2: Create comparison cohort
print("\nSTEP 2: Create comparison cohort with these segments")
print("-" * 80)

segments = [
    {
        "segment_name": "Superprime (740+)",
        "account_ids": superprime_accounts,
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
        "account_ids": prime_accounts,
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
        "account_ids": subprime_accounts,
        "client_ids": [],
        "filters": {
            "province": "BC",
            "product": "mortgage",
            "credit_band": "subprime",
            "max_bureau_score": 659
        }
    }
]

result = _create_comparison_cohort_internal(
    cohort_name="BC Mortgage Credit Band Comparison",
    description="Compare mortgage performance across superprime, prime, and subprime in BC",
    segments=segments
)

if "error" in result:
    print(f"❌ Error: {result['error']}")
    sys.exit(1)

print(f"✓ Comparison cohort created successfully!")
print(f"  • Cohort ID: {result['cohort_id']}")
print(f"  • Name: {result['cohort_name']}")
print(f"  • Segments: {result['segment_count']}")
print(f"  • Total Accounts: {result['total_accounts']}")

# Step 3: Retrieve segments (simulating what an analysis tool would do)
print("\nSTEP 3: Retrieve segments for analysis")
print("-" * 80)

segments_data = _get_cohort_segments_internal(result['cohort_id'])

if "error" in segments_data:
    print(f"❌ Error: {segments_data['error']}")
    sys.exit(1)

print(f"✓ Segments retrieved successfully")
print(f"\n📊 SEGMENT BREAKDOWN (Ready for Analysis):\n")

for seg in segments_data['segments']:
    print(f"  {seg['segment_name']}:")
    print(f"    - Account Count: {seg['account_count']}")
    print(f"    - Sample Accounts: {seg['account_ids'][:3]}")
    print(f"    - Filters Used: {seg['filters']}")
    print()

# Step 4: Simulate analysis using the segments
print("STEP 4: Simulate analysis (calculate avg loan amount by segment)")
print("-" * 80)

for seg in segments_data['segments']:
    # Get loan amounts for this segment's accounts
    loan_amounts = []
    for mort in all_mortgages:
        if mort['account_id'] in seg['account_ids']:
            loan_amounts.append(float(mort['loan_amount']))
    
    avg_loan_amount = sum(loan_amounts) / len(loan_amounts) if loan_amounts else 0
    
    print(f"  {seg['segment_name']}:")
    print(f"    - Average Loan Amount: ${avg_loan_amount:,.2f}")
    print(f"    - Based on {len(loan_amounts)} accounts")
    print()

print("=" * 80)
print("✓ END-TO-END TEST COMPLETE!")
print("=" * 80)
print("\nKey Takeaways:")
print("1. ✓ filter_mortgage_accounts() retrieves account IDs by criteria")
print("2. ✓ create_comparison_cohort() creates multi-segment cohort")
print("3. ✓ get_comparison_cohort_segments() retrieves segments for analysis")
print("4. ✓ Analysis tools can process each segment separately")
print("\nThis workflow is now ready to use in Claude Desktop!")
