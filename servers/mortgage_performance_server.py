"""
Mortgage Performance MCP Server
Provides tools for accessing mortgage performance snapshots and metrics.
"""

import pyarrow.parquet as pq
from pathlib import Path
from typing import Optional
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Mortgage Performance Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
MORT_PERF_FILE = DATA_DIR / "mortgage_performance_snapshots.parquet"


def load_mortgage_performance(account_id: Optional[str] = None):
    """Load mortgage performance data from Parquet."""
    table = pq.read_table(MORT_PERF_FILE)
    df = table.to_pandas()
    
    if account_id is not None:
        df = df[df['account_id'] == account_id]
    
    return df.to_dict('records')


@mcp.tool()
def describe_mortgage_performance_schema() -> dict:
    """
    Returns field definitions for mortgage_performance_snapshots table.
    
    Returns:
        Dictionary containing schema information for mortgage performance fields
    """
    schema = {
        "table_name": "mortgage_performance_snapshots",
        "fields": [
            {"name": "account_id", "type": "VARCHAR(20)", "description": "Unique account identifier"},
            {"name": "snapshot_date", "type": "DATE", "description": "Date of performance snapshot"},
            {"name": "months_on_book", "type": "INT", "description": "Months since mortgage origination"},
            {"name": "current_balance", "type": "DECIMAL(12,2)", "description": "Outstanding principal balance"},
            {"name": "scheduled_payment", "type": "DECIMAL(10,2)", "description": "Scheduled monthly payment"},
            {"name": "actual_payment", "type": "DECIMAL(10,2)", "description": "Actual payment received"},
            {"name": "principal_paid", "type": "DECIMAL(10,2)", "description": "Principal portion of payment"},
            {"name": "interest_paid", "type": "DECIMAL(10,2)", "description": "Interest portion of payment"},
            {"name": "days_past_due", "type": "INT", "description": "Days past due (0, 30, 60, 90)"},
            {"name": "is_charged_off", "type": "BOOLEAN", "description": "Whether mortgage is charged off"},
            {"name": "current_property_value", "type": "DECIMAL(12,2)", "description": "Current estimated property value"},
            {"name": "current_ltv", "type": "DECIMAL(5,2)", "description": "Current loan-to-value ratio"},
            {"name": "prepayment_amount", "type": "DECIMAL(10,2)", "description": "Extra principal payment amount"},
            {"name": "modification_flag", "type": "BOOLEAN", "description": "Whether loan was modified this period"},
            {"name": "forbearance_flag", "type": "BOOLEAN", "description": "Whether in forbearance"}
        ],
        "row_count": 36000,
        "time_series": True,
        "months_available": 12
    }
    return schema


@mcp.tool()
def get_mortgage_performance_by_account(account_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    """
    Returns complete performance history for a single mortgage account.
    
    Args:
        account_id: The unique account identifier (e.g., 'M00001')
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
    
    Returns:
        Time series of performance metrics for the mortgage
    """
    data = load_mortgage_performance(account_id)
    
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
def get_mortgage_performance_snapshot(account_id: str, snapshot_date: str = "2024-11-01") -> dict:
    """
    Returns current performance metrics for a mortgage at a specific date.
    
    Args:
        account_id: The unique account identifier (e.g., 'M00001')
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
    
    Returns:
        Performance metrics for the mortgage at the specified date
    """
    data = load_mortgage_performance(account_id)
    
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
def get_mortgage_performance_summary(snapshot_date: str = "2024-11-01") -> dict:
    """
    Returns aggregated performance metrics for all mortgages at a specific date.
    
    Args:
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
    
    Returns:
        Summary statistics including balance, LTV, payment rate, DPD rates, prepayment
    """
    all_data = load_mortgage_performance()
    snapshot_data = [row for row in all_data if row['snapshot_date'] == snapshot_date]
    
    if not snapshot_data:
        return {
            "error": f"No data found for snapshot_date {snapshot_date}"
        }
    
    # Calculate statistics
    balances = [float(row['current_balance']) for row in snapshot_data]
    ltv_ratios = [float(row['current_ltv']) for row in snapshot_data]
    dpd_30_plus = sum(1 for row in snapshot_data if int(row['days_past_due']) >= 30)
    charged_off = sum(1 for row in snapshot_data if row['is_charged_off'] == 'True')
    prepayments = [float(row['prepayment_amount']) for row in snapshot_data if float(row['prepayment_amount']) > 0]
    
    return {
        "snapshot_date": snapshot_date,
        "account_count": len(snapshot_data),
        "total_balance": round(sum(balances), 2),
        "average_balance": round(sum(balances) / len(balances), 2),
        "average_ltv": round(sum(ltv_ratios) / len(ltv_ratios), 2),
        "dpd_30_plus_rate": round(dpd_30_plus / len(snapshot_data) * 100, 2),
        "charge_off_rate": round(charged_off / len(snapshot_data) * 100, 2),
        "prepayment_count": len(prepayments),
        "average_prepayment": round(sum(prepayments) / len(prepayments), 2) if prepayments else 0
    }


@mcp.tool()
def get_mortgage_performance_profile_by_cohort_segments(cohort_id: str, snapshot_date: str = "2024-12-01") -> dict:
    """
    Generate comprehensive performance profiles for each segment in a comparison cohort.
    
    This tool automatically aggregates performance metrics across all mortgage accounts
    in each segment of a comparison cohort at a specific snapshot date.
    
    Args:
        cohort_id: The comparison cohort ID (e.g., 'cohort_cmp_20251206_232337')
        snapshot_date: The snapshot date for performance data (YYYY-MM-DD format, default: 2024-12-01)
    
    Returns:
        Dictionary with performance profiles for each segment including:
        - Current balance statistics (avg, min, max)
        - Delinquency rates (30+, 60+, 90+ DPD)
        - Charge-off rate
        - Payment statistics
        - Prepayment statistics
    
    Example:
        get_mortgage_performance_profile_by_cohort_segments(
            cohort_id="cohort_cmp_20251206_232337",
            snapshot_date="2024-12-01"
        )
        Returns detailed performance profiles for each segment in the cohort
    """
    from cohort_utils import resolve_comparison_cohort_segments
    
    # Resolve the cohort to get segments with account IDs
    segments_data = resolve_comparison_cohort_segments(cohort_id)
    
    if not segments_data:
        return {
            "error": f"Cohort {cohort_id} not found or has no segments"
        }
    
    # Load all mortgage performance data
    all_performance = load_mortgage_performance()
    
    # Filter to the requested snapshot date
    snapshot_data = [p for p in all_performance if p['snapshot_date'] == snapshot_date]
    
    if not snapshot_data:
        return {
            "error": f"No performance data found for snapshot date {snapshot_date}"
        }
    
    # Create lookup by account_id
    perf_by_account = {p['account_id']: p for p in snapshot_data}
    
    # Profile each segment
    segment_profiles = []
    
    for segment_name, segment_info in segments_data.items():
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
        scheduled_payments = [float(p['scheduled_payment']) for p in segment_performance]
        actual_payments = [float(p['actual_payment']) for p in segment_performance]
        
        # Delinquency counts
        dpd_30_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 30)
        dpd_60_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 60)
        dpd_90_plus = sum(1 for p in segment_performance if int(p['days_past_due']) >= 90)
        charged_off = sum(1 for p in segment_performance if p['is_charged_off'] == 'True')
        
        # Prepayments
        prepayments = [float(p['prepayment_amount']) for p in segment_performance if float(p['prepayment_amount']) > 0]
        
        total_accounts = len(segment_performance)
        
        segment_profiles.append({
            "segment_name": segment_name,
            "filters": filters,
            "account_count": total_accounts,
            "snapshot_date": snapshot_date,
            "balance_stats": {
                "total": round(sum(balances), 2),
                "average": round(sum(balances) / len(balances), 2),
                "min": round(min(balances), 2),
                "max": round(max(balances), 2),
                "median": round(sorted(balances)[len(balances) // 2], 2)
            },
            "payment_stats": {
                "avg_scheduled_payment": round(sum(scheduled_payments) / len(scheduled_payments), 2),
                "avg_actual_payment": round(sum(actual_payments) / len(actual_payments), 2),
                "total_scheduled": round(sum(scheduled_payments), 2),
                "total_actual": round(sum(actual_payments), 2)
            },
            "delinquency_rates": {
                "dpd_30_plus": {
                    "count": dpd_30_plus,
                    "rate": round(dpd_30_plus / total_accounts * 100, 2)
                },
                "dpd_60_plus": {
                    "count": dpd_60_plus,
                    "rate": round(dpd_60_plus / total_accounts * 100, 2)
                },
                "dpd_90_plus": {
                    "count": dpd_90_plus,
                    "rate": round(dpd_90_plus / total_accounts * 100, 2)
                }
            },
            "charge_off_rate": {
                "count": charged_off,
                "rate": round(charged_off / total_accounts * 100, 2)
            },
            "prepayment_stats": {
                "accounts_with_prepayment": len(prepayments),
                "prepayment_rate": round(len(prepayments) / total_accounts * 100, 2),
                "avg_prepayment_amount": round(sum(prepayments) / len(prepayments), 2) if prepayments else 0,
                "total_prepayment": round(sum(prepayments), 2) if prepayments else 0
            }
        })
    
    return {
        "cohort_id": cohort_id,
        "snapshot_date": snapshot_date,
        "total_segments": len(segment_profiles),
        "segments": segment_profiles,
        "message": f"Profiled {sum(s['account_count'] for s in segment_profiles)} mortgage performance snapshots across {len(segment_profiles)} segments"
    }


if __name__ == "__main__":
    mcp.run()
