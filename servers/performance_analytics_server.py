"""
Performance Analytics MCP Server
Provides flexible performance views for cohort analysis with MOB and calendar time dimensions.

Uses 3-tool hybrid approach:
1. get_vintage_performance - MOB-based lifecycle analysis
2. get_calendar_performance_trends - Calendar month trends
3. get_current_cohort_snapshot - Latest performance dashboard
"""

import duckdb
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Dict, List, Any
from datetime import datetime
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Performance Analytics Server")


def convert_numpy_types(obj):
    """
    Recursively convert numpy types to native Python types for JSON serialization.
    
    Args:
        obj: Any object that might contain numpy types
        
    Returns:
        Object with all numpy types converted to Python types
    """
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif pd.isna(obj):
        return None
    else:
        return obj

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
CARD_PERF_FILE = DATA_DIR / "card_performance_snapshots.parquet"
MORT_PERF_FILE = DATA_DIR / "mortgage_performance_snapshots.parquet"
CARD_ORIG_FILE = DATA_DIR / "card_origination_drivers.parquet"
MORT_ORIG_FILE = DATA_DIR / "mortgage_origination_drivers.parquet"
COHORT_SEGMENTS_FILE = DATA_DIR / "cohort_segments.parquet"

# Metric definitions registry
METRIC_DEFINITIONS = {
    "writeoff_rate_per_open": {
        "name": "Write-off Rate per Open",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": True,
        "products": ["card", "mortgage"],
        "description": "Rate of accounts/dollars charged off relative to open population",
        
        "period": {
            "units": {
                "numerator": "COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END)",
                "denominator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(CASE WHEN is_charged_off = 'True' THEN CAST(current_balance AS FLOAT) ELSE 0 END)",
                "denominator": "LAG(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        },
        
        "cumulative": {
            "units": {
                "numerator": "SUM(COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END)) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(SUM(CASE WHEN is_charged_off = 'True' THEN CAST(current_balance AS FLOAT) ELSE 0 END)) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "delinquency_rate": {
        "name": "30+ DPD Rate",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": False,
        "products": ["card", "mortgage"],
        "description": "Point-in-time delinquency rate (accounts/dollars 30+ days past due)",
        
        "period": {
            "units": {
                "numerator": "SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN 1 ELSE 0 END)",
                "denominator": "COUNT(*)"
            },
            "dollars": {
                "numerator": "SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN CAST(current_balance AS FLOAT) ELSE 0 END)",
                "denominator": "SUM(CAST(current_balance AS FLOAT))"
            }
        }
    },
    
    "balance": {
        "name": "Average Balance",
        "unit": "$",
        "supports_dollar_basis": False,
        "supports_cumulative": False,
        "products": ["card", "mortgage"],
        "description": "Average current balance across open accounts",
        
        "period": {
            "calculation": "AVG(CAST(current_balance AS FLOAT))"
        }
    },
    
    "close_rate_per_open": {
        "name": "Close Rate per Open",
        "unit": "%",
        "supports_dollar_basis": False,
        "supports_cumulative": True,
        "products": ["card", "mortgage"],
        "description": "Rate of accounts closed relative to prior period open accounts",
        
        "period": {
            "units": {
                "numerator": "COUNT(CASE WHEN is_closed = 'True' THEN 1 END)",
                "denominator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        },
        
        "cumulative": {
            "units": {
                "numerator": "SUM(COUNT(CASE WHEN is_closed = 'True' THEN 1 END)) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "prepayment_rate": {
        "name": "Prepayment Rate",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": False,
        "products": ["mortgage"],
        "description": "Rate of mortgages with prepayment activity (point-in-time)",
        
        "period": {
            "units": {
                "numerator": "COUNT(CASE WHEN CAST(prepayment_amount AS FLOAT) > 0 THEN 1 END)",
                "denominator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(CASE WHEN CAST(prepayment_amount AS FLOAT) > 0 THEN CAST(prepayment_amount AS FLOAT) ELSE 0 END)",
                "denominator": "LAG(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "utilization_rate": {
        "name": "Credit Utilization Rate",
        "unit": "%",
        "supports_dollar_basis": False,
        "supports_cumulative": False,
        "products": ["card"],
        "description": "Average balance divided by average credit limit",
        
        "period": {
            "calculation": "(SUM(CAST(current_balance AS FLOAT)) / NULLIF(SUM(CAST(credit_limit AS FLOAT)), 0)) * 100"
        }
    }
}


def _validate_parameters(
    metric: str,
    product_type: str,
    metric_basis: str,
    cumulative: bool
) -> Dict[str, Any]:
    """Validate parameter combinations."""
    errors = []
    warnings = []
    
    metric_def = METRIC_DEFINITIONS.get(metric)
    if not metric_def:
        errors.append(f"Unknown metric: {metric}. Available: {list(METRIC_DEFINITIONS.keys())}")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    if product_type not in metric_def["products"]:
        errors.append(f"{metric} not available for {product_type}")
    
    if metric_basis == "dollars" and not metric_def.get("supports_dollar_basis", False):
        errors.append(f"{metric} does not support dollar-based calculation")
    
    if cumulative and not metric_def.get("supports_cumulative", False):
        errors.append(f"{metric} does not support cumulative calculation (point-in-time metric)")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }


def _build_metric_sql(
    metric: str,
    metric_basis: str,
    cumulative: bool,
    time_field: str,
    groupby_fields: List[str]
) -> str:
    """Generate SQL expression for metric calculation."""
    metric_def = METRIC_DEFINITIONS[metric]
    groupby_str = ", ".join(groupby_fields)
    
    # Simple calculation (balance, etc.)
    if "calculation" in metric_def.get("period", {}):
        return f"{metric_def['period']['calculation']} as metric_value"
    
    # Ratio calculation (rates)
    calc_type = "cumulative" if cumulative else "period"
    calc_def = metric_def[calc_type][metric_basis]
    
    num = calc_def["numerator"].replace("{groupby}", groupby_str).replace("{time_field}", time_field)
    den = calc_def["denominator"].replace("{groupby}", groupby_str).replace("{time_field}", time_field)
    
    return f"({num}::FLOAT / NULLIF({den}, 0)) * 100 as metric_value"


def _get_performance_view(
    cohort_id: str,
    product_type: str,
    metric: str,
    time_dimension: str,
    metric_basis: str,
    cumulative: bool,
    comparison_dimension: str
) -> dict:
    """
    Core implementation for performance views.
    Shared by all 3 public-facing tools.
    """
    # Validate parameters
    validation = _validate_parameters(metric, product_type, metric_basis, cumulative)
    if not validation["valid"]:
        return {"error": validation["errors"][0], "all_errors": validation["errors"]}
    
    # File paths
    if product_type == "card":
        perf_file = str(CARD_PERF_FILE)
        orig_file = str(CARD_ORIG_FILE)
    else:
        perf_file = str(MORT_PERF_FILE)
        orig_file = str(MORT_ORIG_FILE)
    
    cohort_file = str(COHORT_SEGMENTS_FILE)
    
    # Time field
    time_field = "months_on_book" if time_dimension == "mob" else "snapshot_date"
    
    # Build groupby fields
    groupby_fields = []
    if comparison_dimension in ["segment", "both"]:
        groupby_fields.append("segment_name")
    if comparison_dimension in ["vintage_quarter", "both"]:
        groupby_fields.append("vintage_quarter")
    
    if not groupby_fields:
        return {"error": "comparison_dimension must be 'segment', 'vintage_quarter', or 'both'"}
    
    # Build metric SQL
    metric_sql = _build_metric_sql(metric, metric_basis, cumulative, time_field, groupby_fields)
    
    # Build full query
    groupby_str = ", ".join(groupby_fields + [time_field])
    select_fields = ", ".join(groupby_fields)
    
    sql = f"""
    WITH performance_with_metadata AS (
        SELECT 
            p.*,
            cs.segment_name,
            o.origination_date,
            CONCAT('Q', QUARTER(CAST(o.origination_date AS DATE)), ' ', YEAR(CAST(o.origination_date AS DATE))) as vintage_quarter
        FROM 
            read_parquet('{perf_file}') p
            INNER JOIN read_parquet('{cohort_file}') cs 
                ON p.account_id = cs.account_id
            INNER JOIN read_parquet('{orig_file}') o 
                ON p.account_id = o.account_id
        WHERE 
            cs.cohort_id = '{cohort_id}'
    )
    SELECT 
        {select_fields},
        {time_field},
        COUNT(*) as account_count,
        SUM(CAST(current_balance AS FLOAT)) as total_balance,
        {metric_sql}
    FROM performance_with_metadata
    GROUP BY {groupby_str}
    ORDER BY {select_fields}, {time_field}
    """
    
    try:
        # Execute query
        conn = duckdb.connect(':memory:')
        result_df = conn.execute(sql).df()
        conn.close()
        
        if len(result_df) == 0:
            return {
                "error": "No performance data found for cohort",
                "cohort_id": cohort_id,
                "sql_query": sql
            }
        
        # Structure results
        data = {}
        metric_def = METRIC_DEFINITIONS[metric]
        
        # Group by comparison dimensions
        if comparison_dimension == "segment":
            for segment in result_df['segment_name'].unique():
                seg_data = result_df[result_df['segment_name'] == segment]
                data[segment] = {}
                for _, row in seg_data.iterrows():
                    time_key = f"mob_{int(row[time_field])}" if time_dimension == "mob" else str(row[time_field])
                    data[segment][time_key] = {
                        "value": float(round(row['metric_value'], 2)) if pd.notna(row['metric_value']) else None,
                        "account_count": int(row['account_count']),
                        "total_balance": float(round(row['total_balance'], 2))
                    }
        
        elif comparison_dimension == "vintage_quarter":
            for vintage in result_df['vintage_quarter'].unique():
                vin_data = result_df[result_df['vintage_quarter'] == vintage]
                data[vintage] = {}
                for _, row in vin_data.iterrows():
                    time_key = f"mob_{int(row[time_field])}" if time_dimension == "mob" else str(row[time_field])
                    data[vintage][time_key] = {
                        "value": float(round(row['metric_value'], 2)) if pd.notna(row['metric_value']) else None,
                        "account_count": int(row['account_count']),
                        "total_balance": float(round(row['total_balance'], 2))
                    }
        
        else:  # both
            for segment in result_df['segment_name'].unique():
                data[segment] = {}
                seg_data = result_df[result_df['segment_name'] == segment]
                for vintage in seg_data['vintage_quarter'].unique():
                    vin_seg_data = seg_data[seg_data['vintage_quarter'] == vintage]
                    data[segment][vintage] = {}
                    for _, row in vin_seg_data.iterrows():
                        time_key = f"mob_{int(row[time_field])}" if time_dimension == "mob" else str(row[time_field])
                        data[segment][vintage][time_key] = {
                            "value": float(round(row['metric_value'], 2)) if pd.notna(row['metric_value']) else None,
                            "account_count": int(row['account_count']),
                            "total_balance": float(round(row['total_balance'], 2))
                        }
        
        # Build response
        return {
            "cohort_id": cohort_id,
            "product_type": product_type,
            "metric": metric,
            "metric_name": metric_def["name"],
            "metric_unit": metric_def["unit"],
            "metric_basis": metric_basis,
            "cumulative": cumulative,
            "time_dimension": time_dimension,
            "comparison_dimension": comparison_dimension,
            "data": data,
            "summary": {
                "total_accounts": int(result_df['account_count'].sum()),
                "comparison_groups": len(data),
                "time_periods": len(result_df[time_field].unique())
            }
        }
        
    except Exception as e:
        return {
            "error": f"Query execution failed: {str(e)}",
            "sql_query": sql
        }


@mcp.tool()
def get_vintage_performance(
    cohort_id: str,
    product_type: str,
    metric: str,
    metric_basis: str = "units",
    cumulative: bool = False,
    comparison_dimension: str = "segment"
) -> dict:
    """
    Analyze how cohort segments perform across months on book (MOB).
    
    This shows lifecycle patterns - how accounts perform at same maturity stage
    regardless of calendar date.
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        metric: What to measure
            - writeoff_rate_per_open: Write-off rate as % of prior MOB open accounts
            - delinquency_rate: % of accounts 30+ DPD
            - balance: Average current balance
        metric_basis: "units" (count-based) or "dollars" (balance-based)
        cumulative: False for period metrics, True for cumulative totals
        comparison_dimension: 
            - "segment": Compare cohort segments (Superprime, Prime, Subprime)
            - "vintage_quarter": Compare quarterly vintages (Q1 2024, Q2 2024, etc.)
            - "both": Panel view with segments AND vintages
    
    Returns:
        Dictionary with MOB-based curves for each comparison group
    """
    return _get_performance_view(
        cohort_id=cohort_id,
        product_type=product_type,
        metric=metric,
        time_dimension="mob",
        metric_basis=metric_basis,
        cumulative=cumulative,
        comparison_dimension=comparison_dimension
    )


@mcp.tool()
def get_calendar_performance_trends(
    cohort_id: str,
    product_type: str,
    metric: str,
    metric_basis: str = "units",
    comparison_dimension: str = "segment"
) -> dict:
    """
    Track how cohort segments perform month-over-month in calendar time.
    
    This shows point-in-time trends - how segments perform in the same calendar
    period, mixing accounts of different ages (MOBs).
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        metric: What to measure (same options as get_vintage_performance)
        metric_basis: "units" (count-based) or "dollars" (balance-based)
        comparison_dimension: "segment", "vintage_quarter", or "both"
    
    Returns:
        Dictionary with calendar month trends for each comparison group
    
    Note: Cumulative metrics not supported (use get_vintage_performance for cumulative)
    """
    return _get_performance_view(
        cohort_id=cohort_id,
        product_type=product_type,
        metric=metric,
        time_dimension="calendar_month",
        metric_basis=metric_basis,
        cumulative=False,  # Fixed: No cumulative for calendar trends
        comparison_dimension=comparison_dimension
    )


@mcp.tool()
def get_current_cohort_snapshot(
    cohort_id: str,
    product_type: str,
    comparison_dimension: str = "segment"
) -> dict:
    """
    Get latest performance metrics for all segments at most recent snapshot date.
    
    This provides a dashboard view with multiple metrics at once for the current state.
    Useful for monitoring current cohort health and comparing segments side-by-side.
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        comparison_dimension: "segment", "vintage_quarter", or "both"
    
    Returns:
        Dictionary with current metrics for each comparison group:
        - delinquency_rate (units & dollars)
        - balance
        - utilization_rate (cards only)
        - account_count
        - latest_snapshot_date
    """
    # File paths
    if product_type == "card":
        perf_file = str(CARD_PERF_FILE)
        orig_file = str(CARD_ORIG_FILE)
    else:
        perf_file = str(MORT_PERF_FILE)
        orig_file = str(MORT_ORIG_FILE)
    
    cohort_file = str(COHORT_SEGMENTS_FILE)
    
    # Build groupby fields
    groupby_fields = []
    if comparison_dimension in ["segment", "both"]:
        groupby_fields.append("segment_name")
    if comparison_dimension in ["vintage_quarter", "both"]:
        groupby_fields.append("vintage_quarter")
    
    if not groupby_fields:
        return {"error": "comparison_dimension must be 'segment', 'vintage_quarter', or 'both'"}
    
    groupby_str = ", ".join(groupby_fields)
    select_fields = ", ".join(groupby_fields)
    
    # Build SQL for latest snapshot with multiple metrics
    sql = f"""
    WITH performance_with_metadata AS (
        SELECT 
            p.*,
            cs.segment_name,
            o.origination_date,
            CONCAT('Q', QUARTER(CAST(o.origination_date AS DATE)), ' ', YEAR(CAST(o.origination_date AS DATE))) as vintage_quarter
        FROM 
            read_parquet('{perf_file}') p
            INNER JOIN read_parquet('{cohort_file}') cs 
                ON p.account_id = cs.account_id
            INNER JOIN read_parquet('{orig_file}') o 
                ON p.account_id = o.account_id
        WHERE 
            cs.cohort_id = '{cohort_id}'
    ),
    latest_date AS (
        SELECT MAX(snapshot_date) as max_date FROM performance_with_metadata
    )
    SELECT 
        {select_fields},
        MAX(snapshot_date) as snapshot_date,
        COUNT(*) as account_count,
        SUM(CAST(current_balance AS FLOAT)) as total_balance,
        AVG(CAST(current_balance AS FLOAT)) as avg_balance,
        
        -- Delinquency rate (units)
        (SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN 1 ELSE 0 END)::FLOAT / 
         NULLIF(COUNT(*), 0)) * 100 as delinquency_rate_units,
        
        -- Delinquency rate (dollars)
        (SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN CAST(current_balance AS FLOAT) ELSE 0 END) / 
         NULLIF(SUM(CAST(current_balance AS FLOAT)), 0)) * 100 as delinquency_rate_dollars
         {", (SUM(CAST(current_balance AS FLOAT)) / NULLIF(SUM(CAST(credit_limit AS FLOAT)), 0)) * 100 as utilization_rate" if product_type == "card" else ""}
    FROM performance_with_metadata
    WHERE snapshot_date = (SELECT max_date FROM latest_date)
    GROUP BY {groupby_str}
    ORDER BY {select_fields}
    """
    
    try:
        # Execute query
        conn = duckdb.connect(':memory:')
        result_df = conn.execute(sql).df()
        conn.close()
        
        if len(result_df) == 0:
            return {
                "error": "No performance data found for cohort",
                "cohort_id": cohort_id
            }
        
        # Structure results
        data = {}
        latest_date = result_df['snapshot_date'].iloc[0]
        
        # Group by comparison dimensions
        if comparison_dimension == "segment":
            for segment in result_df['segment_name'].unique():
                seg_data = result_df[result_df['segment_name'] == segment].iloc[0]
                data[str(segment)] = {
                    "account_count": int(seg_data['account_count']),
                    "total_balance": float(round(seg_data['total_balance'], 2)),
                    "avg_balance": float(round(seg_data['avg_balance'], 2)),
                    "delinquency_rate_units": float(round(seg_data['delinquency_rate_units'], 2)) if pd.notna(seg_data['delinquency_rate_units']) else 0.0,
                    "delinquency_rate_dollars": float(round(seg_data['delinquency_rate_dollars'], 2)) if pd.notna(seg_data['delinquency_rate_dollars']) else 0.0
                }
                if product_type == "card":
                    data[str(segment)]["utilization_rate"] = float(round(seg_data['utilization_rate'], 2)) if pd.notna(seg_data['utilization_rate']) else 0.0
        
        elif comparison_dimension == "vintage_quarter":
            for vintage in result_df['vintage_quarter'].unique():
                vin_data = result_df[result_df['vintage_quarter'] == vintage].iloc[0]
                data[str(vintage)] = {
                    "account_count": int(vin_data['account_count']),
                    "total_balance": float(round(vin_data['total_balance'], 2)),
                    "avg_balance": float(round(vin_data['avg_balance'], 2)),
                    "delinquency_rate_units": float(round(vin_data['delinquency_rate_units'], 2)) if pd.notna(vin_data['delinquency_rate_units']) else 0.0,
                    "delinquency_rate_dollars": float(round(vin_data['delinquency_rate_dollars'], 2)) if pd.notna(vin_data['delinquency_rate_dollars']) else 0.0
                }
                if product_type == "card":
                    data[str(vintage)]["utilization_rate"] = float(round(vin_data['utilization_rate'], 2)) if pd.notna(vin_data['utilization_rate']) else 0.0
        
        else:  # both
            for segment in result_df['segment_name'].unique():
                data[str(segment)] = {}
                seg_data = result_df[result_df['segment_name'] == segment]
                for vintage in seg_data['vintage_quarter'].unique():
                    vin_seg_data = seg_data[seg_data['vintage_quarter'] == vintage].iloc[0]
                    data[str(segment)][str(vintage)] = {
                        "account_count": int(vin_seg_data['account_count']),
                        "total_balance": float(round(vin_seg_data['total_balance'], 2)),
                        "avg_balance": float(round(vin_seg_data['avg_balance'], 2)),
                        "delinquency_rate_units": float(round(vin_seg_data['delinquency_rate_units'], 2)) if pd.notna(vin_seg_data['delinquency_rate_units']) else 0.0,
                        "delinquency_rate_dollars": float(round(vin_seg_data['delinquency_rate_dollars'], 2)) if pd.notna(vin_seg_data['delinquency_rate_dollars']) else 0.0
                    }
                    if product_type == "card":
                        data[str(segment)][str(vintage)]["utilization_rate"] = float(round(vin_seg_data['utilization_rate'], 2)) if pd.notna(vin_seg_data['utilization_rate']) else 0.0
        
        return {
            "cohort_id": cohort_id,
            "product_type": product_type,
            "snapshot_date": str(latest_date),
            "comparison_dimension": comparison_dimension,
            "data": data,
            "summary": {
                "total_accounts": int(result_df['account_count'].sum()),
                "comparison_groups": len(data)
            }
        }
        
    except Exception as e:
        return {
            "error": f"Query execution failed: {str(e)}",
            "sql_query": sql
        }


if __name__ == "__main__":
    mcp.run()
