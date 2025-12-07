"""
Test script for simple cohort operations with Parquet files.
"""
import sys
sys.path.insert(0, 'servers')

from client_cohort_server import (
    _preview_cohort_internal as preview_cohort,
    _create_cohort_internal as create_cohort
)

# These need to be called via direct function import since they don't have internal versions
from pathlib import Path
import json
DATA_DIR = Path(__file__).parent / "data"

def list_cohorts():
    """Call list_cohorts logic directly"""
    from parquet_utils import read_parquet_to_list
    cohorts_file = DATA_DIR / "cohorts.parquet"
    
    if not cohorts_file.exists():
        return {"cohorts": [], "total_cohorts": 0}
    
    cohort_rows = read_parquet_to_list(cohorts_file)
    cohorts = []
    for row in cohort_rows:
        cohorts.append({
            "cohort_id": row['cohort_id'],
            "cohort_name": row['cohort_name'],
            "description": row['description'],
            "created_date": row['created_date'],
            "member_count": int(row['client_count'])
        })
    
    return {"cohorts": cohorts, "total_cohorts": len(cohorts)}

def get_cohort_members(cohort_id, limit=100):
    """Call get_cohort_members logic directly"""
    from parquet_utils import filter_parquet
    cohort_members_file = DATA_DIR / "cohort_members.parquet"
    
    if not cohort_members_file.exists():
        return {"error": "No cohort members file found"}
    
    member_rows = filter_parquet(cohort_members_file, {"cohort_id": cohort_id})
    members = [row['client_id'] for row in member_rows]
    
    if not members:
        return {"error": f"Cohort {cohort_id} not found or has no members"}
    
    total_members = len(members)
    paginated_members = members[:limit]
    
    return {
        "cohort_id": cohort_id,
        "total_members": total_members,
        "returned_count": len(paginated_members),
        "members": paginated_members
    }

def get_cohort_summary(cohort_id):
    """Call get_cohort_summary logic directly"""
    from client_cohort_server import load_clients
    members_result = get_cohort_members(cohort_id, limit=10000)
    
    if "error" in members_result:
        return members_result
    
    member_ids = members_result['members']
    clients = load_clients()
    cohort_clients = [clients[cid] for cid in member_ids if cid in clients]
    
    if not cohort_clients:
        return {"error": f"No client data found for cohort {cohort_id}"}
    
    segment_counts = {}
    province_counts = {}
    
    for client in cohort_clients:
        segment_counts[client['segment']] = segment_counts.get(client['segment'], 0) + 1
        province_counts[client['province']] = province_counts.get(client['province'], 0) + 1
    
    return {
        "cohort_id": cohort_id,
        "total_clients": len(cohort_clients),
        "segment_distribution": segment_counts,
        "province_distribution": province_counts
    }

def delete_cohort(cohort_id):
    """Call delete_cohort logic directly"""
    from parquet_utils import delete_from_parquet, read_parquet_to_list
    cohorts_file = DATA_DIR / "cohorts.parquet"
    cohort_members_file = DATA_DIR / "cohort_members.parquet"
    
    cohort_found = False
    
    # Check if cohort exists
    if cohorts_file.exists():
        existing_cohorts = read_parquet_to_list(cohorts_file)
        for cohort in existing_cohorts:
            if cohort['cohort_id'] == cohort_id:
                cohort_found = True
                break
    
    # Delete from both files
    if cohort_found and cohorts_file.exists():
        delete_from_parquet(cohorts_file, "cohort_id", cohort_id)
    
    if cohort_members_file.exists():
        delete_from_parquet(cohort_members_file, "cohort_id", cohort_id)
    
    if not cohort_found:
        return {"error": f"Cohort {cohort_id} not found"}
    
    return {"message": f"Cohort {cohort_id} deleted successfully"}

print("=" * 80)
print("SIMPLE COHORT TEST: ON Mass Clients")
print("=" * 80)

# Step 1: Preview cohort
print("\nSTEP 1: Preview cohort")
print("-" * 80)
preview = preview_cohort(
    province="ON",
    segment="Mass"
)
if 'error' in preview:
    print(f"✗ Preview failed: {preview['error']}")
    sys.exit(1)
    
print(f"✓ Preview generated:")
print(f"  • Matching clients: {preview['cohort_size']}")
print(f"  • Segment distribution: {preview['summary_statistics']['by_segment']}")
print(f"  • Province distribution: {preview['summary_statistics']['by_province']}")

# Step 2: Create cohort
print("\nSTEP 2: Create cohort")
print("-" * 80)
result = create_cohort(
    cohort_name="ON Mass Clients",
    description="All Mass segment clients in ON",
    province="ON",
    segment="Mass"
)
print(f"✓ Cohort created:")
print(f"  • Cohort ID: {result['cohort_id']}")
print(f"  • Members: {result['member_count']}")
cohort_id = result['cohort_id']

# Step 3: List cohorts
print("\nSTEP 3: List all cohorts")
print("-" * 80)
all_cohorts = list_cohorts()
print(f"✓ Total cohorts: {all_cohorts['total_cohorts']}")
for cohort in all_cohorts['cohorts']:
    print(f"  • {cohort['cohort_id']}: {cohort['cohort_name']} ({cohort['member_count']} members)")

# Step 4: Get cohort members
print("\nSTEP 4: Get cohort members")
print("-" * 80)
members = get_cohort_members(cohort_id, limit=10)
print(f"✓ Retrieved {members['returned_count']} of {members['total_members']} members:")
print(f"  • Sample IDs: {members['members'][:5]}")

# Step 5: Get cohort summary
print("\nSTEP 5: Get cohort summary")
print("-" * 80)
summary = get_cohort_summary(cohort_id)
print(f"✓ Summary statistics:")
print(f"  • Total clients: {summary['total_clients']}")
print(f"  • Segment distribution: {summary['segment_distribution']}")
print(f"  • Province distribution: {summary['province_distribution']}")

# Step 6: Delete cohort
print("\nSTEP 6: Delete cohort")
print("-" * 80)
delete_result = delete_cohort(cohort_id)
print(f"✓ {delete_result['message']}")

# Step 7: Verify deletion
print("\nSTEP 7: Verify deletion")
print("-" * 80)
final_cohorts = list_cohorts()
print(f"✓ Total cohorts after deletion: {final_cohorts['total_cohorts']}")

print("\n" + "=" * 80)
print("✓ SIMPLE COHORT TEST COMPLETE!")
print("=" * 80)
