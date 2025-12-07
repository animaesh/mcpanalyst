"""
Test script for MCP servers
Run with: uv run test_servers.py
"""

# Test Client & Cohort Server
print("=" * 60)
print("Testing Client & Cohort Server")
print("=" * 60)

from client_cohort_server import describe_client_schema, get_client_by_id, get_clients_summary

# Test 1: Get schema
print("\n1. Get Client Schema:")
schema = describe_client_schema()
print(f"Table: {schema['table_name']}")
print(f"Fields: {len(schema['fields'])}")
print(f"Row count: {schema['row_count']}")

# Test 2: Get specific client
print("\n2. Get Client by ID (C00001):")
client = get_client_by_id("C00001")
if "error" not in client:
    print(f"Client ID: {client['client']['client_id']}")
    print(f"Segment: {client['client']['segment']}")
    print(f"Province: {client['client']['province']}")
else:
    print(client['error'])

# Test 3: Get summary for Mass segment
print("\n3. Get Summary for Mass Segment:")
summary = get_clients_summary(segment="Mass")
print(f"Total clients: {summary['total_clients']}")
print(f"Segment distribution: {summary['segment_distribution']}")

print("\n" + "=" * 60)
print("Testing Client Risk Server")
print("=" * 60)

from client_risk_server import describe_risk_macro_schema, get_client_risk_timeseries, get_cohort_risk_summary

# Test 4: Get risk schema
print("\n4. Get Risk Schema:")
risk_schema = describe_risk_macro_schema()
print(f"Table: {risk_schema['table_name']}")
print(f"Row count: {risk_schema['row_count']}")
print(f"Time series: {risk_schema['time_series']}")

# Test 5: Get client risk time series
print("\n5. Get Client Risk Time Series (C00001):")
risk_ts = get_client_risk_timeseries("C00001")
if "error" not in risk_ts:
    print(f"Client: {risk_ts['client_id']}")
    print(f"Data points: {risk_ts['data_points']}")
    print(f"Date range: {risk_ts['date_range']['start']} to {risk_ts['date_range']['end']}")
else:
    print(risk_ts['error'])

# Test 6: Get cohort risk summary
print("\n6. Get Cohort Risk Summary (2024-11-01):")
risk_summary = get_cohort_risk_summary(snapshot_date="2024-11-01")
if "error" not in risk_summary:
    print(f"Snapshot date: {risk_summary['snapshot_date']}")
    print(f"Client count: {risk_summary['client_count']}")
    print(f"Avg bureau score: {risk_summary['bureau_score']['average']}")
    print(f"Insolvency rate: {risk_summary['insolvency_rate']}%")
else:
    print(risk_summary['error'])

print("\n" + "=" * 60)
print("Testing Card Origination Server")
print("=" * 60)

from card_origination_server import get_card_origination_by_account, get_card_origination_summary

# Test 7: Get card origination by account
print("\n7. Get Card Origination by Account (A00001):")
card_orig = get_card_origination_by_account("A00001")
if "error" not in card_orig:
    acct = card_orig['account']
    print(f"Account: {acct['account_id']}")
    print(f"Card type: {acct['card_type']}")
    print(f"Credit limit: ${acct['initial_credit_limit']}")
    print(f"APR: {acct['origination_apr']}%")
else:
    print(card_orig['error'])

# Test 8: Get card origination summary
print("\n8. Get Card Origination Summary:")
card_summary = get_card_origination_summary()
if "error" not in card_summary:
    print(f"Total accounts: {card_summary['total_accounts']}")
    print(f"Avg credit limit: ${card_summary['average_credit_limit']}")
    print(f"Avg APR: {card_summary['average_apr']}%")
    print(f"Card types: {card_summary['card_type_distribution']}")
else:
    print(card_summary['error'])

print("\n" + "=" * 60)
print("Testing Card Performance Server")
print("=" * 60)

from card_performance_server import get_card_performance_snapshot, get_card_performance_summary

# Test 9: Get card performance snapshot
print("\n9. Get Card Performance Snapshot (A00001, 2024-11-01):")
card_perf = get_card_performance_snapshot("A00001", "2024-11-01")
if "error" not in card_perf:
    metrics = card_perf['metrics']
    print(f"Account: {card_perf['account_id']}")
    print(f"Balance: ${metrics['current_balance']}")
    print(f"Utilization: {float(metrics['utilization_rate']) * 100:.1f}%")
    print(f"Days past due: {metrics['days_past_due']}")
else:
    print(card_perf['error'])

# Test 10: Get card performance summary
print("\n10. Get Card Performance Summary (2024-11-01):")
perf_summary = get_card_performance_summary("2024-11-01")
if "error" not in perf_summary:
    print(f"Account count: {perf_summary['account_count']}")
    print(f"Total balance: ${perf_summary['total_balance']:,.2f}")
    print(f"Avg utilization: {perf_summary['average_utilization']:.2f}")
    print(f"DPD 30+ rate: {perf_summary['dpd_30_plus_rate']:.2f}%")
else:
    print(perf_summary['error'])

print("\n" + "=" * 60)
print("All tests completed!")
print("=" * 60)
