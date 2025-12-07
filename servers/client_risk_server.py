"""
Client Risk & Macro MCP Server
Provides tools for accessing client risk metrics and macroeconomic data.
"""

import pyarrow.parquet as pq
from pathlib import Path
from typing import Optional
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Client Risk & Macro Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
RISK_FILE = DATA_DIR / "client_risk_macro.parquet"


def load_risk_data(client_id: Optional[str] = None):
    """Load risk and macro data from Parquet."""
    table = pq.read_table(RISK_FILE)
    df = table.to_pandas()
    
    if client_id is not None:
        df = df[df['client_id'] == client_id]
    
    return df.to_dict('records')


@mcp.tool()
def describe_risk_macro_schema() -> dict:
    """
    Returns field definitions for client_risk_macro table with all metrics.
    
    Returns:
        Dictionary containing schema information for risk and macro fields
    """
    schema = {
        "table_name": "client_risk_macro",
        "fields": [
            {"name": "client_id", "type": "VARCHAR(20)", "description": "Unique client identifier"},
            {"name": "snapshot_date", "type": "DATE", "description": "Date of the snapshot"},
            {"name": "bureau_score", "type": "INT", "description": "Credit bureau score (300-850)"},
            {"name": "internal_risk_score", "type": "DECIMAL(5,2)", "description": "Internal risk score (0-100)"},
            {"name": "debt_to_income_ratio", "type": "DECIMAL(5,2)", "description": "Debt-to-income ratio"},
            {"name": "is_insolvent", "type": "BOOLEAN", "description": "Insolvency flag"},
            {"name": "unemployment_rate_province", "type": "DECIMAL(4,2)", "description": "Provincial unemployment rate"},
            {"name": "house_price_index_province", "type": "DECIMAL(8,2)", "description": "Provincial house price index"},
            {"name": "gdp_growth_rate_national", "type": "DECIMAL(4,2)", "description": "National GDP growth rate"}
        ],
        "row_count": 120000,
        "time_series": True,
        "months_available": 12
    }
    return schema


@mcp.tool()
def get_client_risk_timeseries(client_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    """
    Returns time series of risk and macro metrics for a single client.
    
    Args:
        client_id: The unique client identifier (e.g., 'C00001')
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
    
    Returns:
        Time series data for the client with risk and macro metrics
    """
    data = load_risk_data(client_id)
    
    if not data:
        return {
            "error": f"No risk data found for client {client_id}"
        }
    
    # Apply date filters if provided
    if start_date:
        data = [row for row in data if row['snapshot_date'] >= start_date]
    if end_date:
        data = [row for row in data if row['snapshot_date'] <= end_date]
    
    # Sort by date
    data.sort(key=lambda x: x['snapshot_date'])
    
    return {
        "client_id": client_id,
        "data_points": len(data),
        "date_range": {
            "start": data[0]['snapshot_date'] if data else None,
            "end": data[-1]['snapshot_date'] if data else None
        },
        "time_series": data
    }


@mcp.tool()
def get_cohort_risk_summary(
    segment: Optional[str] = None,
    snapshot_date: str = "2024-11-01"
) -> dict:
    """
    Returns aggregated risk statistics for a cohort at a specific point in time.
    
    Args:
        segment: Filter by segment (Mass, Affluent, Premium)
        snapshot_date: Date for the snapshot (YYYY-MM-DD)
    
    Returns:
        Summary statistics of risk metrics for the cohort
    """
    # Load all risk data for the snapshot date
    all_data = load_risk_data()
    snapshot_data = [row for row in all_data if row['snapshot_date'] == snapshot_date]
    
    if not snapshot_data:
        return {
            "error": f"No data found for snapshot_date {snapshot_date}"
        }
    
    # Calculate statistics
    bureau_scores = [int(row['bureau_score']) for row in snapshot_data]
    internal_scores = [float(row['internal_risk_score']) for row in snapshot_data]
    dti_ratios = [float(row['debt_to_income_ratio']) for row in snapshot_data]
    insolvency_count = sum(1 for row in snapshot_data if row['is_insolvent'] == 'True')
    
    return {
        "snapshot_date": snapshot_date,
        "client_count": len(snapshot_data),
        "bureau_score": {
            "average": round(sum(bureau_scores) / len(bureau_scores), 1),
            "min": min(bureau_scores),
            "max": max(bureau_scores)
        },
        "internal_risk_score": {
            "average": round(sum(internal_scores) / len(internal_scores), 1),
            "min": round(min(internal_scores), 1),
            "max": round(max(internal_scores), 1)
        },
        "debt_to_income_ratio": {
            "average": round(sum(dti_ratios) / len(dti_ratios), 2),
            "min": round(min(dti_ratios), 2),
            "max": round(max(dti_ratios), 2)
        },
        "insolvency_rate": round(insolvency_count / len(snapshot_data) * 100, 2)
    }


if __name__ == "__main__":
    mcp.run()
