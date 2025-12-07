"""
Update all MCP servers to use Parquet files instead of CSV

This script will:
1. Update cohort_utils.py to use Parquet
2. Note which functions in each server need updating
"""

SERVERS_TO_UPDATE = {
    "client_cohort_server.py": [
        "load_clients() - DONE already updated header",
        "_create_cohort_internal() - writes to cohorts.csv and cohort_members.csv",
        "list_cohorts() - reads from cohorts.csv",
        "get_cohort_members() - reads from cohort_members.csv",
        "get_cohort_summary() - reads from cohort_members.csv",
        "delete_cohort() - deletes from cohorts.csv and cohort_members.csv",
        "_create_comparison_cohort_internal() - writes to cohorts_v2.csv and cohort_segments.csv",
        "_get_cohort_segments_internal() - reads from cohort_segments.csv"
    ],
    "card_origination_server.py": [
        "load_card_originations() - reads from card_origination_drivers.csv",
        "All analysis functions use load_card_originations()"
    ],
    "card_performance_server.py": [
        "load_card_performance() - reads from card_performance_snapshots.csv"
    ],
    "mortgage_origination_server.py": [
        "load_mortgage_originations() - reads from mortgage_origination_drivers.csv",
        "filter_mortgage_accounts() - reads from mortgage_origination_drivers.csv and master_clients.csv"
    ],
    "mortgage_performance_server.py": [
        "load_mortgage_performance() - reads from mortgage_performance_snapshots.csv"
    ],
    "client_risk_server.py": [
        "load_client_risk() - reads from client_risk_macro.csv"
    ],
    "cohort_utils.py": [
        "resolve_cohort_to_clients() - reads from cohort_members.csv",
        "resolve_cohort_to_accounts() - reads from cohort_members.csv and account files",
        "resolve_comparison_cohort_segments() - reads from cohort_segments.csv"
    ]
}

print("=" * 80)
print("Server Update Plan for Parquet Migration")
print("=" * 80)
print()

for server, functions in SERVERS_TO_UPDATE.items():
    print(f"\n📄 {server}")
    print("-" * 80)
    for func in functions:
        print(f"  • {func}")

print("\n" + "=" * 80)
print("Strategy: Update load functions to use parquet_utils.read_parquet_to_list()")
print("          Update write operations to use parquet_utils.write_parquet()")
print("=" * 80)
