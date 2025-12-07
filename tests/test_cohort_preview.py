"""
Test script to demonstrate the new two-step cohort creation workflow
"""

import sys
sys.path.insert(0, 'servers')

from client_cohort_server import _preview_cohort_internal, _create_cohort_internal

print("=" * 80)
print("STEP 1: Preview the cohort before creating it")
print("=" * 80)

# Preview a cohort with specific filters
preview = _preview_cohort_internal(
    segment="Mass",
    province="ON"
)

if "error" in preview:
    print(f"❌ Error: {preview['error']}")
    print(f"   {preview.get('suggestion', '')}")
else:
    print(f"\n✓ PREVIEW SUCCESSFUL")
    print(f"\n{preview['filter_logic']}")
    print(f"\n📊 COHORT SIZE: {preview['cohort_size']} clients ({preview['percentage_of_total']}% of total)")
    
    print(f"\n📈 SUMMARY STATISTICS:")
    stats = preview['summary_statistics']
    print(f"  • Total Members: {stats['total_members']}")
    print(f"  • By Segment: {stats['by_segment']}")
    print(f"  • By Province: {stats['by_province']}")
    print(f"  • By Age Band: {stats['by_age_band']}")
    print(f"  • Primary Bank %: {stats['primary_bank_percentage']}%")
    print(f"  • Avg Tenure: {stats['average_tenure_months']} months")
    
    print(f"\n👥 SAMPLE CLIENTS (first 5):")
    for client in preview['sample_clients']:
        print(f"  • {client['client_id']}: {client['segment']}, {client['province']}, {client['age_band']}")
    
    print(f"\n" + "=" * 80)
    print("STEP 2: User reviews and approves - now create the cohort")
    print("=" * 80)
    
    # If user approves, create the cohort with the same filters
    result = _create_cohort_internal(
        cohort_name="Mass Ontario Clients",
        description="All Mass segment clients in Ontario",
        segment="Mass",
        province="ON"
    )
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
    else:
        print(f"\n✓ COHORT CREATED SUCCESSFULLY")
        print(f"  • Cohort ID: {result['cohort_id']}")
        print(f"  • Name: {result['cohort_name']}")
        print(f"  • Members: {result['member_count']}")
        print(f"  • {result['message']}")

print("\n" + "=" * 80)
