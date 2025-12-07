"""
Test the new comparison cohort functionality
"""

import sys
sys.path.insert(0, 'servers')

from client_cohort_server import _create_comparison_cohort_internal, _get_cohort_segments_internal

print("=" * 80)
print("TEST: Create Comparison Cohort for BC Mortgages by Credit Band")
print("=" * 80)

# Simulate: User wants to compare BC mortgage holders across credit bands
# In reality, another tool would filter the mortgage data and provide these IDs

segments_to_compare = [
    {
        "segment_name": "Superprime (740+)",
        "account_ids": ["M00001", "M00002", "M00003", "M00010", "M00015"],
        "client_ids": ["C00101", "C00102", "C00103", "C00110", "C00115"],
        "filters": {
            "province": "BC",
            "product": "mortgage",
            "credit_band": "superprime",
            "min_bureau_score": 740
        }
    },
    {
        "segment_name": "Prime (660-739)",
        "account_ids": ["M00100", "M00101", "M00102", "M00110"],
        "client_ids": ["C00201", "C00202", "C00203", "C00210"],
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
        "account_ids": ["M00200", "M00201", "M00210"],
        "client_ids": ["C00301", "C00302", "C00310"],
        "filters": {
            "province": "BC",
            "product": "mortgage",
            "credit_band": "subprime",
            "max_bureau_score": 659
        }
    }
]

# Create the comparison cohort
result = _create_comparison_cohort_internal(
    cohort_name="BC Mortgage Credit Band Comparison",
    description="Compare mortgage performance across superprime, prime, and subprime in BC",
    segments=segments_to_compare
)

if "error" in result:
    print(f"\n❌ Error: {result['error']}")
else:
    print(f"\n✓ COMPARISON COHORT CREATED")
    print(f"  • Cohort ID: {result['cohort_id']}")
    print(f"  • Name: {result['cohort_name']}")
    print(f"  • Type: {result['cohort_type']}")
    print(f"  • Segments: {result['segment_count']}")
    print(f"  • Total Clients: {result['total_clients']}")
    print(f"  • Total Accounts: {result['total_accounts']}")
    
    print(f"\n📊 SEGMENT BREAKDOWN:")
    for seg in result['segments']:
        print(f"\n  {seg['segment_name']}:")
        print(f"    - Clients: {seg['client_count']}")
        print(f"    - Accounts: {seg['account_count']}")
        print(f"    - Filters: {seg['filters']}")
    
    print(f"\n{result['message']}")
    
    # Now retrieve the segments
    print(f"\n" + "=" * 80)
    print("TEST: Retrieve Segments for Analysis")
    print("=" * 80)
    
    segments_data = _get_cohort_segments_internal(result['cohort_id'])
    
    if "error" in segments_data:
        print(f"\n❌ Error: {segments_data['error']}")
    else:
        print(f"\n✓ SEGMENTS RETRIEVED")
        print(f"  • Cohort ID: {segments_data['cohort_id']}")
        print(f"  • Segment Count: {segments_data['segment_count']}")
        
        print(f"\n📋 SEGMENT DETAILS (Ready for Analysis):")
        for seg in segments_data['segments']:
            print(f"\n  Segment {seg['segment_order'] + 1}: {seg['segment_name']}")
            print(f"    - {seg['client_count']} clients: {seg['client_ids'][:3]}..." if len(seg['client_ids']) > 3 else f"    - {seg['client_count']} clients: {seg['client_ids']}")
            print(f"    - {seg['account_count']} accounts: {seg['account_ids'][:3]}..." if len(seg['account_ids']) > 3 else f"    - {seg['account_count']} accounts: {seg['account_ids']}")
            print(f"    - Applied filters: {seg['filters']}")

print("\n" + "=" * 80)
print("✓ TEST COMPLETE - Comparison cohorts ready for analysis!")
print("=" * 80)
