"""
Credit Card Performance MCP Server
Provides tools for accessing credit card performance snapshots and metrics.
"""

import pyarrow.parquet as pq
from pathlib import Path
from typing import Optional, List
from fastmcp import FastMCP
from cohort_utils import resolve_cohort_to_accounts, is_valid_cohort

# Initialize FastMCP server
mcp = FastMCP("Credit Card Performance Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
CARD_PERF_FILE = DATA_DIR / "card_performance_snapshots.parquet"
CARD_ORIG_FILE = DATA_DIR / "card_origination_drivers.parquet"


def load_card_performance(account_id: Optional[str] = None):
    """Load card performance data from Parquet."""
    table = pq.read_table(CARD_PERF_FILE)
    df = table.to_pandas()
    
    if account_id is not None:
        df = df[df['account_id'] == account_id]
    
    return df.to_dict('records')


@mcp.tool()
def describe_card_performance_schema() -> dict:
    """
    Returns field definitions for card_performance_snapshots table.
    
    Returns:
        Dictionary containing schema information for card performance fields
    """
    schema = {
        "table_name": "card_performance_snapshots",
        "fields": [
            {"name": "account_id", "type": "VARCHAR(20)", "description": "Unique account identifier"},
            {"name": "snapshot_date", "type": "DATE", "description": "Date of performance snapshot"},
            {"name": "months_on_book", "type": "INT", "description": "Months since account origination"},
            {"name": "current_balance", "type": "DECIMAL(10,2)", "description": "Outstanding balance"},
            {"name": "credit_limit", "type": "DECIMAL(10,2)", "description": "Current credit limit"},
            {"name": "utilization_rate", "type": "DECIMAL(5,2)", "description": "Balance / credit limit"},
            {"name": "min_payment_due", "type": "DECIMAL(10,2)", "description": "Minimum payment amount"},
            {"name": "payment_amount", "type": "DECIMAL(10,2)", "description": "Actual payment made"},
            {"name": "days_past_due", "type": "INT", "description": "Days past due (0, 30, 60, 90, 120+)"},
            {"name": "is_charged_off", "type": "BOOLEAN", "description": "Whether account is charged off"},
            {"name": "monthly_purchases", "type": "DECIMAL(10,2)", "description": "Purchase volume this month"},
            {"name": "monthly_cash_advances", "type": "DECIMAL(10,2)", "description": "Cash advance volume this month"},
            {"name": "interest_charged", "type": "DECIMAL(10,2)", "description": "Interest charged this month"},
            {"name": "fees_charged", "type": "DECIMAL(10,2)", "description": "Fees charged this month"}
        ],
        "row_count": 96000,
        "time_series": True,
        "months_available": 12
    }
    return schema


@mcp.tool()
def get_card_performance_by_account(account_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    """
    Returns complete performance history for a single card account.
    
    Args:
        account_id: The unique account identifier (e.g., 'A00001')
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
    
    Returns:
        Time series of performance metrics for the account
    """
    data = load_card_performance(account_id)
    
    if not data:
        return {
            "error": f"No performance data found for account {account_id}"
        }
    
    # Apply date filters
    if start_date:
        data = [row for row in data if row['snapshot_date'] >= start_date]
    if end_date:
        data = [row for row in data if row['snapshot_date'] <= end_date]
    
    # Sort by date
    data.sort(key=lambda x: x['snapshot_date'])
    
    return {
        "account_id": account_id,
        "data_points": len(data),
        "date_range": {
            "start": data[0]['snapshot_date'] if data else None,
            "end": data[-1]['snapshot_date'] if data else None
        },
        "performance_history": data
    }


@mcp.tool()
def get_card_performance_snapshot(account_id: str, snapshot_date: str = "2024-11-01") -> dict:
    """
    Returns current/latest performance metrics for an account at a specific date.
    
    Args:
        account_id: The unique account identifier (e.g., 'A00001')
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
    
    Returns:
        Performance metrics for the account at the specified date
    """
    data = load_card_performance(account_id)
    
    # Find the snapshot for the specified date
    snapshot = None
    for row in data:
        if row['snapshot_date'] == snapshot_date:
            snapshot = row
            break
    
    if not snapshot:
        return {
            "error": f"No performance data found for account {account_id} on {snapshot_date}",
            "available_dates": sorted(set(row['snapshot_date'] for row in data))
        }
    
    return {
        "account_id": account_id,
        "snapshot_date": snapshot_date,
        "metrics": snapshot
    }


@mcp.tool()
def get_card_performance_summary(snapshot_date: str = "2024-11-01", cohort_id: Optional[str] = None) -> dict:
    """
    Returns aggregated performance metrics for accounts at a specific date.
    Can filter by cohort_id to analyze specific client groups.
    
    Args:
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
        cohort_id: Optional cohort identifier to filter accounts by client membership
    
    Returns:
        Summary statistics of performance metrics across filtered accounts
    """
    # Resolve cohort to account IDs if provided
    target_account_ids = None
    if cohort_id:
        try:
            target_account_ids = set(resolve_cohort_to_accounts(cohort_id, CARD_ORIG_FILE))
        except ValueError as e:
            return {"error": str(e)}
    
    all_data = load_card_performance()
    snapshot_data = [row for row in all_data if row['snapshot_date'] == snapshot_date]
    
    # Filter by cohort accounts if specified
    if target_account_ids:
        snapshot_data = [row for row in snapshot_data if row['account_id'] in target_account_ids]
    
    if not snapshot_data:
        error_msg = f"No data found for snapshot_date {snapshot_date}"
        if cohort_id:
            error_msg += f" and cohort {cohort_id}"
        return {"error": error_msg}
    
    # Calculate statistics
    balances = [float(row['current_balance']) for row in snapshot_data]
    utilization_rates = [float(row['utilization_rate']) for row in snapshot_data]
    dpd_30_plus = sum(1 for row in snapshot_data if int(row['days_past_due']) >= 30)
    charged_off = sum(1 for row in snapshot_data if row['is_charged_off'] == 'True')
    
    result = {
        "snapshot_date": snapshot_date,
        "account_count": len(snapshot_data),
        "total_balance": round(sum(balances), 2),
        "average_balance": round(sum(balances) / len(balances), 2),
        "average_utilization": round(sum(utilization_rates) / len(utilization_rates), 2),
        "dpd_30_plus_rate": round(dpd_30_plus / len(snapshot_data) * 100, 2),
        "charge_off_rate": round(charged_off / len(snapshot_data) * 100, 2)
    }
    
    if cohort_id:
        result["cohort_id"] = cohort_id
        result["cohort_filtered"] = True
    
    return result


@mcp.tool()
def get_card_performance_by_cohort(cohort_id: str, snapshot_date: str = "2024-11-01") -> dict:
    """
    Convenience tool: Get card performance summary for a specific cohort.
    This is a wrapper around get_card_performance_summary with cohort_id.
    
    Args:
        cohort_id: The cohort identifier
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
    
    Returns:
        Performance summary for the cohort's card accounts
    """
    return get_card_performance_summary(snapshot_date=snapshot_date, cohort_id=cohort_id)


def _get_card_performance_profile_by_cohort_segments_internal(cohort_id: str, snapshot_date: str = "2024-11-26"):
    """
    Internal function to get card performance profiles for all segments in a comparison cohort.
    
    Args:
        cohort_id: The comparison cohort identifier
        snapshot_date: Date for the performance snapshot (YYYY-MM-DD)
    
    Returns:
        Dictionary with performance profiles for each segment
    """
    from client_cohort_server import _get_cohort_segments_internal
    
    # Get segments for this cohort
    segments_result = _get_cohort_segments_internal(cohort_id)
    segments_list = segments_result.get('segments', [])
    
    # Load all performance data for the snapshot date
    table = pq.read_table(CARD_PERF_FILE)
    df = table.to_pandas()
    df = df[df['snapshot_date'] == snapshot_date]
    perf_data = df.to_dict('records')
    
    # Index performance by account_id
    perf_by_account = {p['account_id']: p for p in perf_data}
    
    # Build profile for each segment
    segment_profiles = []
    
    for segment_info in segments_list:
        segment_name = segment_info['segment_name']
        account_ids = segment_info['account_ids']
        filters = segment_info.get('filters', {})
        
        # Get performance data for accounts in this segment
        segment_performance = [perf_by_account[aid] for aid in account_ids if aid in perf_by_account]
        
        if not segment_performance:
            segment_profiles.append({
                "segment_name": segment_name,
                "account_count": 0,
                "error": "No performance data found for accounts in this segment"
            })
            continue
        
        # Calculate metrics
        balances = [float(p['current_balance']) for p in segment_performance]
        credit_limits = [float(p['credit_limit']) for p in segment_performance]
        utilizations = [float(p['utilization_rate']) for p in segment_performance]
        payment_amounts = [float(p['payment_amount']) for p in segment_performance]
        min_payments = [float(p['min_payment_due']) for p in segment_performance]
        
        # Payment rates (payment / balance)
        payment_rates = []
        for p in segment_performance:
            balance = float(p['current_balance'])
            payment = float(p['payment_amount'])
            if balance > 0:
                payment_rates.append(payment / balance * 100)
        
        # Delinquency counts
        dpd_30_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 30)
        dpd_60_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 60)
        dpd_90_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 90)
        charged_off = sum(1 for p in segment_performance if p['is_charged_off'] == 'True')
        
        total_accounts = len(segment_performance)
        
        segment_profiles.append({
            "segment_name": segment_name,
            "filters": filters,
            "account_count": total_accounts,
            "snapshot_date": snapshot_date,
            "balance": {
                "total": round(sum(balances), 2),
                "avg": round(sum(balances) / len(balances), 2),
                "min": round(min(balances), 2),
                "max": round(max(balances), 2),
                "median": round(sorted(balances)[len(balances) // 2], 2)
            },
            "credit_limit": {
                "total": round(sum(credit_limits), 2),
                "avg": round(sum(credit_limits) / len(credit_limits), 2),
                "min": round(min(credit_limits), 2),
                "max": round(max(credit_limits), 2),
                "median": round(sorted(credit_limits)[len(credit_limits) // 2], 2)
            },
            "utilization": {
                "avg": round(sum(utilizations) / len(utilizations), 2),
                "min": round(min(utilizations), 2),
                "max": round(max(utilizations), 2),
                "median": round(sorted(utilizations)[len(utilizations) // 2], 2)
            },
            "payment_stats": {
                "avg_payment": round(sum(payment_amounts) / len(payment_amounts), 2),
                "avg_min_payment": round(sum(min_payments) / len(min_payments), 2),
                "total_payment": round(sum(payment_amounts), 2),
                "total_min_payment": round(sum(min_payments), 2)
            },
            "payment_rate": {
                "avg": round(sum(payment_rates) / len(payment_rates), 2) if payment_rates else 0,
                "min": round(min(payment_rates), 2) if payment_rates else 0,
                "max": round(max(payment_rates), 2) if payment_rates else 0,
                "median": round(sorted(payment_rates)[len(payment_rates) // 2], 2) if payment_rates else 0
            },
            "delinquency_rate_30plus": round(dpd_30_plus / total_accounts * 100, 2),
            "delinquency_rate_60plus": round(dpd_60_plus / total_accounts * 100, 2),
            "delinquency_rate_90plus": round(dpd_90_plus / total_accounts * 100, 2),
            "charge_off_rate": round(charged_off / total_accounts * 100, 2)
        })
    
    return {
        "cohort_id": cohort_id,
        "snapshot_date": snapshot_date,
        "total_segments": len(segment_profiles),
        "segments": segment_profiles
    }


@mcp.tool()
def get_card_performance_profile_by_cohort_segments(cohort_id: str, snapshot_date: str = "2024-11-26") -> dict:
    """
    Get comprehensive card performance profiles for all segments in a comparison cohort.
    
    This tool analyzes card performance for each segment defined in a comparison cohort,
    returning detailed metrics including balances, utilization, delinquency rates, and payment patterns.
    
    **Use this tool instead of calling get_card_performance() individually for each account.**
    This eliminates the need for hundreds of API calls when analyzing large cohorts.
    
    Args:
        cohort_id: The comparison cohort identifier (e.g., "cohort_cmp_20241206_123456")
        snapshot_date: Date for the performance snapshot (YYYY-MM-DD, default: "2024-11-26")
    
    Returns:
        Dictionary containing:
        - cohort_id: The cohort identifier
        - snapshot_date: The snapshot date used
        - total_segments: Number of segments analyzed
        - segments: List of segment profiles, each containing:
            - segment_name: Name of the segment
            - account_count: Number of accounts in segment
            - snapshot_date: Snapshot date
            - balance: {total, avg, min, max, median}
            - credit_limit: {total, avg, min, max, median}
            - utilization: {avg, min, max, median}
            - payment_stats: {avg_payment, avg_min_payment, total_payment, total_min_payment}
            - payment_rate: {avg, min, max, median} - payment as % of balance
            - delinquency_rate_30plus: % of accounts 30+ days past due
            - delinquency_rate_60plus: % of accounts 60+ days past due
            - delinquency_rate_90plus: % of accounts 90+ days past due
            - charge_off_rate: % of accounts charged off
    
    Example:
        # Get performance profiles for Ontario credit card cohort by credit band
        profiles = get_card_performance_profile_by_cohort_segments(
            cohort_id="cohort_cmp_20241206_123456",
            snapshot_date="2024-11-26"
        )
        
        # Access segment data
        for segment in profiles['segments']:
            print(f"{segment['segment_name']}: {segment['account_count']} accounts")
            print(f"  Avg Balance: ${segment['balance']['avg']:,.2f}")
            print(f"  Avg Utilization: {segment['utilization']['avg']:.1f}%")
            print(f"  30+ DPD Rate: {segment['delinquency_rate_30plus']:.2f}%")
    """
    return _get_card_performance_profile_by_cohort_segments_internal(cohort_id, snapshot_date)


if __name__ == "__main__":
    mcp.run()
