"""
Credit Card Origination MCP Server
Provides tools for accessing credit card origination data and drivers.
Uses Parquet files for better performance.
"""

import csv
import pyarrow.parquet as pq
from pathlib import Path
from typing import Optional, List
from datetime import datetime
from fastmcp import FastMCP
from cohort_utils import resolve_cohort_to_clients, resolve_cohort_to_accounts

# Initialize FastMCP server
mcp = FastMCP("Credit Card Origination Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
CARD_ORIG_FILE = DATA_DIR / "card_origination_drivers.parquet"
CLIENTS_FILE = DATA_DIR / "master_clients.parquet"


def load_card_originations(account_id: Optional[str] = None, client_id: Optional[str] = None, client_ids: Optional[set] = None):
    """Load card origination data from Parquet file. Optimized for filtering by multiple clients."""
    # Read Parquet file
    table = pq.read_table(CARD_ORIG_FILE)
    df = table.to_pandas()
    
    # Apply filters
    if account_id:
        df = df[df['account_id'] == account_id]
    if client_id:
        df = df[df['client_id'] == client_id]
    if client_ids:
        df = df[df['client_id'].isin(client_ids)]
    
    return df.to_dict('records')


@mcp.tool()
def describe_card_origination_schema() -> dict:
    """
    Returns field definitions for card_origination_drivers table.
    
    Returns:
        Dictionary containing schema information for card origination fields
    """
    schema = {
        "table_name": "card_origination_drivers",
        "fields": [
            {"name": "account_id", "type": "VARCHAR(20)", "description": "Unique account identifier"},
            {"name": "client_id", "type": "VARCHAR(20)", "description": "Client who owns the account"},
            {"name": "origination_date", "type": "DATE", "description": "Date account was opened"},
            {"name": "card_type", "type": "VARCHAR(30)", "description": "Card type: Cashback, Travel, Premium, Secured"},
            {"name": "initial_credit_limit", "type": "DECIMAL(10,2)", "description": "Initial credit limit at origination"},
            {"name": "origination_apr", "type": "DECIMAL(5,2)", "description": "Annual percentage rate at origination"},
            {"name": "channel", "type": "VARCHAR(20)", "description": "Origination channel: Branch, Online, Phone, Partner"},
            {"name": "promo_flag", "type": "BOOLEAN", "description": "Whether promotional offer was used"},
            {"name": "co_branded", "type": "BOOLEAN", "description": "Whether card is co-branded"},
            {"name": "origination_bureau_score", "type": "INT", "description": "Bureau score at origination"},
            {"name": "origination_dti", "type": "DECIMAL(5,2)", "description": "Debt-to-income ratio at origination"}
        ],
        "row_count": 8000
    }
    return schema


@mcp.tool()
def get_card_origination_by_account(account_id: str) -> dict:
    """
    Retrieves origination details for a single card account by account_id.
    
    Args:
        account_id: The unique account identifier (e.g., 'A00001')
    
    Returns:
        Dictionary containing all origination attributes for the account
    """
    data = load_card_originations(account_id=account_id)
    
    if not data:
        return {
            "error": f"Account {account_id} not found"
        }
    
    return {
        "account": data[0],
        "retrieved_at": "2024-12-06"
    }


@mcp.tool()
def get_card_originations_by_client(client_id: str) -> dict:
    """
    Returns all card accounts for a client with origination attributes.
    
    Args:
        client_id: The unique client identifier (e.g., 'C00001')
    
    Returns:
        List of all card accounts and their origination details for the client
    """
    data = load_card_originations(client_id=client_id)
    
    if not data:
        return {
            "error": f"No card accounts found for client {client_id}"
        }
    
    return {
        "client_id": client_id,
        "account_count": len(data),
        "accounts": data
    }


@mcp.tool()
def get_card_origination_summary(
    card_type: Optional[str] = None,
    channel: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> dict:
    """
    Returns origination statistics for filtered card accounts.
    
    Args:
        card_type: Filter by card type (Cashback, Travel, Premium, Secured)
        channel: Filter by channel (Branch, Online, Phone, Partner)
        start_date: Filter by origination date start (YYYY-MM-DD)
        end_date: Filter by origination date end (YYYY-MM-DD)
    
    Returns:
        Summary statistics including counts, avg limit, APR, channel mix
    """
    data = load_card_originations()
    
    # Apply filters
    filtered_data = []
    for row in data:
        if card_type and row['card_type'] != card_type:
            continue
        if channel and row['channel'] != channel:
            continue
        if start_date and row['origination_date'] < start_date:
            continue
        if end_date and row['origination_date'] > end_date:
            continue
        filtered_data.append(row)
    
    if not filtered_data:
        return {
            "error": "No accounts match the specified filters",
            "filters": {
                "card_type": card_type,
                "channel": channel,
                "start_date": start_date,
                "end_date": end_date
            }
        }
    
    # Calculate statistics
    limits = [float(row['initial_credit_limit']) for row in filtered_data]
    aprs = [float(row['origination_apr']) for row in filtered_data]
    bureau_scores = [int(row['origination_bureau_score']) for row in filtered_data]
    
    channel_counts = {}
    card_type_counts = {}
    promo_count = 0
    
    for row in filtered_data:
        channel_counts[row['channel']] = channel_counts.get(row['channel'], 0) + 1
        card_type_counts[row['card_type']] = card_type_counts.get(row['card_type'], 0) + 1
        if row['promo_flag'] == 'True':
            promo_count += 1
    
    return {
        "total_accounts": len(filtered_data),
        "filters_applied": {
            "card_type": card_type,
            "channel": channel,
            "start_date": start_date,
            "end_date": end_date
        },
        "average_credit_limit": round(sum(limits) / len(limits), 2),
        "average_apr": round(sum(aprs) / len(aprs), 2),
        "average_bureau_score": round(sum(bureau_scores) / len(bureau_scores), 0),
        "channel_distribution": channel_counts,
        "card_type_distribution": card_type_counts,
        "promo_usage_rate": round(promo_count / len(filtered_data) * 100, 1)
    }


@mcp.tool()
def get_available_origination_measures() -> dict:
    """
    Returns all available fields/measures that can be used for grouping and profiling.
    
    Returns:
        Dictionary categorizing fields by type (categorical, continuous) with descriptions
    """
    return {
        "categorical_fields": {
            "from_client_data": {
                "province": "Two-letter province code (ON, QC, BC, etc.)",
                "province_group": "Geographic region (Ontario, Quebec, BC, Prairies, Atlantic)",
                "segment": "Client segment (Mass, Affluent, Premium)",
                "age_band": "Age range (18-25, 26-35, 36-50, 51-65, 66+)",
                "primary_bank_flag": "Primary bank status (True/False)"
            },
            "from_origination_data": {
                "card_type": "Card type (Cashback, Travel, Premium, Secured)",
                "channel": "Origination channel (Branch, Online, Phone, Partner)",
                "promo_flag": "Promotional offer used (True/False)",
                "co_branded": "Co-branded card (True/False)"
            }
        },
        "continuous_fields": {
            "from_client_data": {
                "tenure_months": "Months since client onboarding (will be binned)"
            },
            "from_origination_data": {
                "initial_credit_limit": "Credit limit at origination (will be binned)",
                "origination_apr": "APR at origination (will be binned)",
                "origination_bureau_score": "Bureau score at origination (will be binned)",
                "origination_dti": "Debt-to-income ratio at origination (will be binned)"
            }
        },
        "usage": "Use any field name from above in group_by parameter. Continuous fields will be automatically binned."
    }


def _bin_continuous_value(field_name: str, value: float) -> str:
    """
    Bins continuous variables into categorical ranges.
    
    Args:
        field_name: Name of the field to bin
        value: The numeric value to bin
    
    Returns:
        String representing the bin/range
    """
    try:
        val = float(value)
    except (ValueError, TypeError):
        return "Unknown"
    
    # Define binning rules for each continuous variable
    if field_name == "initial_credit_limit":
        if val < 3000:
            return "$0-$3K"
        elif val < 5000:
            return "$3K-$5K"
        elif val < 10000:
            return "$5K-$10K"
        elif val < 20000:
            return "$10K-$20K"
        elif val < 30000:
            return "$20K-$30K"
        else:
            return "$30K+"
    
    elif field_name == "origination_apr":
        if val < 10:
            return "<10%"
        elif val < 15:
            return "10-15%"
        elif val < 20:
            return "15-20%"
        elif val < 25:
            return "20-25%"
        else:
            return "25%+"
    
    elif field_name == "origination_bureau_score":
        if val < 600:
            return "<600 (Subprime)"
        elif val < 650:
            return "600-650 (Near Prime)"
        elif val < 700:
            return "650-700 (Prime)"
        elif val < 750:
            return "700-750 (Prime Plus)"
        elif val < 800:
            return "750-800 (Super Prime)"
        else:
            return "800+ (Exceptional)"
    
    elif field_name == "origination_dti":
        if val < 0.20:
            return "<20% (Low)"
        elif val < 0.30:
            return "20-30% (Moderate)"
        elif val < 0.40:
            return "30-40% (Elevated)"
        elif val < 0.50:
            return "40-50% (High)"
        else:
            return "50%+ (Very High)"
    
    elif field_name == "tenure_months":
        if val < 6:
            return "<6 months"
        elif val < 12:
            return "6-12 months"
        elif val < 24:
            return "12-24 months"
        elif val < 36:
            return "24-36 months"
        else:
            return "36+ months"
    
    else:
        # Generic binning for unknown fields
        return str(value)


def _is_continuous_field(field_name: str) -> bool:
    """Check if a field should be treated as continuous (needs binning)."""
    continuous_fields = [
        'initial_credit_limit', 'origination_apr', 
        'origination_bureau_score', 'origination_dti',
        'tenure_months'
    ]
    return field_name in continuous_fields


def _get_card_origination_profile_by_cohort_segments_internal(
    cohort_id: str,
    group_by: str,
    include_accounts: bool = False
) -> dict:
    """Internal helper function - can be called by other functions."""
    try:
        import time
        start_time = time.time()
        
        # Step 1: Resolve cohort to client IDs
        client_ids = resolve_cohort_to_clients(cohort_id)
        client_id_set = set(client_ids)
        
        if len(client_ids) > 5000:
            return {
                "error": f"Cohort too large ({len(client_ids)} clients). Please use a smaller cohort (max 5000 clients) for profiling."
            }
        
        # Step 2: Load client data (we may need it for grouping)
        clients_data = {}
        with open(CLIENTS_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['client_id'] in client_id_set:
                    clients_data[row['client_id']] = row
        
        # Step 3: Load card originations for cohort members ONLY (optimized)
        cohort_originations = load_card_originations(client_ids=client_id_set)
        
        if not cohort_originations:
            return {
                "error": f"No card originations found for cohort {cohort_id}",
                "cohort_id": cohort_id,
                "client_count": len(client_ids)
            }
        
        # Step 4: Determine if field is continuous (needs binning)
        is_continuous = _is_continuous_field(group_by)
        
        # Step 5: Group accounts by the specified dimension
        segments = {}
        
        # Get first row to check available fields
        sample_client = clients_data.get(list(clients_data.keys())[0], {}) if clients_data else {}
        sample_orig = cohort_originations[0] if cohort_originations else {}
        
        # Check if field exists in either dataset
        field_source = None
        if group_by in sample_client:
            field_source = "client"
        elif group_by in sample_orig:
            field_source = "origination"
        else:
            return {
                "error": f"Field '{group_by}' not found in client or origination data",
                "available_fields": {
                    "client_fields": list(sample_client.keys()),
                    "origination_fields": list(sample_orig.keys())
                },
                "hint": "Use get_available_origination_measures() to see all valid fields"
            }
        
        for orig in cohort_originations:
            client_id = orig['client_id']
            
            # Get the raw value from the appropriate source
            if field_source == "client":
                if client_id not in clients_data:
                    continue
                raw_value = clients_data[client_id].get(group_by, "Unknown")
            else:  # origination
                raw_value = orig.get(group_by, "Unknown")
            
            # Determine segment key - bin if continuous
            if is_continuous:
                segment_key = _bin_continuous_value(group_by, raw_value)
            else:
                segment_key = str(raw_value)
            
            # Initialize segment if not exists
            if segment_key not in segments:
                segments[segment_key] = []
            
            segments[segment_key].append(orig)
        
        # Step 5: Calculate profiles for each segment
        profiles = {}
        
        for segment_key, segment_originations in segments.items():
            # Calculate statistics
            account_count = len(segment_originations)
            
            limits = [float(row['initial_credit_limit']) for row in segment_originations]
            aprs = [float(row['origination_apr']) for row in segment_originations]
            bureau_scores = [int(row['origination_bureau_score']) for row in segment_originations]
            dti_ratios = [float(row['origination_dti']) for row in segment_originations]
            
            # Distributions
            card_type_counts = {}
            channel_counts = {}
            promo_count = 0
            co_branded_count = 0
            
            for row in segment_originations:
                card_type_counts[row['card_type']] = card_type_counts.get(row['card_type'], 0) + 1
                channel_counts[row['channel']] = channel_counts.get(row['channel'], 0) + 1
                if row['promo_flag'] == 'True':
                    promo_count += 1
                if row['co_branded'] == 'True':
                    co_branded_count += 1
            
            profile = {
                "account_count": account_count,
                "average_credit_limit": round(sum(limits) / len(limits), 2),
                "min_credit_limit": round(min(limits), 2),
                "max_credit_limit": round(max(limits), 2),
                "average_apr": round(sum(aprs) / len(aprs), 2),
                "min_apr": round(min(aprs), 2),
                "max_apr": round(max(aprs), 2),
                "average_bureau_score": round(sum(bureau_scores) / len(bureau_scores), 0),
                "min_bureau_score": min(bureau_scores),
                "max_bureau_score": max(bureau_scores),
                "average_dti": round(sum(dti_ratios) / len(dti_ratios), 2),
                "card_type_distribution": card_type_counts,
                "channel_distribution": channel_counts,
                "promo_usage_rate": round(promo_count / account_count * 100, 1),
                "co_branded_rate": round(co_branded_count / account_count * 100, 1),
                "approval_rate": 1.0  # All records in CSV are approved accounts
            }
            
            # Optionally include account IDs
            if include_accounts:
                profile["account_ids"] = [row['account_id'] for row in segment_originations]
            
            profiles[segment_key] = profile
        
        # Step 6: Add summary information
        execution_time = time.time() - start_time
        return {
            "cohort_id": cohort_id,
            "grouped_by": group_by,
            "total_cohort_clients": len(client_ids),
            "total_card_accounts": len(cohort_originations),
            "segment_count": len(segments),
            "segments": profiles,
            "segment_keys": list(profiles.keys()),
            "execution_time_seconds": round(execution_time, 2)
        }
        
    except ValueError as e:
        return {"error": str(e)}
    except Exception as e:
        import traceback
        return {
            "error": f"Unexpected error: {str(e)}",
            "details": traceback.format_exc()
        }


@mcp.tool()
def get_card_origination_profile_by_cohort_segments(
    cohort_id: str,
    group_by: str,
    include_accounts: bool = False
) -> dict:
    """
    Creates origination profiles for different segments within a cohort.
    Automatically groups cohort members by ANY valid field and profiles each group.
    Handles both categorical and continuous variables (auto-bins continuous fields).
    
    Args:
        cohort_id: The cohort identifier to analyze
        group_by: ANY field name from client or origination data. Examples:
                  Categorical: 'province', 'segment', 'card_type', 'channel', 'promo_flag'
                  Continuous: 'initial_credit_limit', 'origination_apr', 'origination_bureau_score', 'origination_dti'
                  (Continuous fields will be automatically binned into ranges)
        include_accounts: If True, includes list of account_ids in each segment (default: False)
    
    Returns:
        Dictionary with profiles for each segment within the cohort, including:
        - Account count per segment
        - Average credit limit, APR, bureau score per segment
        - Card type and channel distribution per segment
        - For continuous group_by: bins/ranges as segment keys
        - Optional: List of account IDs per segment
    
    Examples:
        # Categorical grouping
        profiles = get_card_origination_profile_by_cohort_segments(
            cohort_id="cohort_001",
            group_by="province"
        )
        # Returns: ON, QC, BC segments
        
        # Continuous grouping (auto-binned)
        profiles = get_card_origination_profile_by_cohort_segments(
            cohort_id="cohort_001",
            group_by="origination_bureau_score"
        )
        # Returns: <600, 600-650, 650-700, 700-750, 750-800, 800+ segments
    
    Note: Use get_available_origination_measures() to see all valid field names.
    """
    return _get_card_origination_profile_by_cohort_segments_internal(cohort_id, group_by, include_accounts)


@mcp.tool()
def get_origination_metrics_for_plotting(
    cohort_id: str,
    group_by: str,
    metrics: List[str] = ["avg_credit_limit", "approval_rate", "avg_apr"]
) -> dict:
    """
    Get origination metrics formatted for easy visualization.
    
    **FAST alternative to plot_origination_metrics_by_segment**
    Returns data in a format ready for plotting with any tool (matplotlib, Excel, etc.)
    
    Args:
        cohort_id: ID of the cohort to analyze
        group_by: Field to segment by (province, segment, card_type, origination_bureau_score, etc.)
        metrics: List of metrics to extract. Options:
            - "avg_credit_limit": Average credit limit
            - "approval_rate": Approval rate (%)
            - "avg_apr": Average APR (%)
            - "avg_bureau_score": Average bureau score
            - "avg_dti": Average DTI ratio
            - "account_count": Number of accounts
    
    Returns:
        Dictionary with segments and metric values ready for plotting
    
    Example:
        get_origination_metrics_for_plotting(
            cohort_id="cohort_20241206_123456",
            group_by="province",
            metrics=["avg_credit_limit", "approval_rate", "avg_apr"]
        )
    """
    try:
        # Get the profile data
        profile_data = _get_card_origination_profile_by_cohort_segments_internal(
            cohort_id=cohort_id,
            group_by=group_by,
            include_accounts=False
        )
        
        if "error" in profile_data:
            return profile_data
        
        segments_data = profile_data["segments"]
        segment_names = list(segments_data.keys())
        
        if not segment_names:
            return {"error": "No segments found in profile data"}
        
        # Extract metric values for each segment (map field names correctly)
        metric_values = {}
        field_mapping = {
            "avg_credit_limit": "average_credit_limit",
            "avg_apr": "average_apr",
            "avg_bureau_score": "average_bureau_score",
            "avg_dti": "average_dti",
            "account_count": "account_count",
            "approval_rate": "approval_rate"
        }
        
        for metric in metrics:
            values = []
            actual_field = field_mapping.get(metric, metric)
            
            for segment in segment_names:
                seg_data = segments_data[segment]
                
                if actual_field in seg_data:
                    value = seg_data[actual_field]
                    # Convert approval rate to percentage
                    if metric == "approval_rate":
                        value = value * 100 if value else 0
                    values.append(value)
                else:
                    values.append(0)
            
            metric_values[metric] = values
        
        # Format data for plotting
        metric_labels = {
            "avg_credit_limit": "Average Credit Limit ($)",
            "approval_rate": "Approval Rate (%)",
            "avg_apr": "Average APR (%)",
            "avg_bureau_score": "Average Bureau Score",
            "avg_dti": "Average DTI Ratio (%)",
            "account_count": "Account Count"
        }
        
        # Create formatted output
        plot_data = []
        for segment in segment_names:
            row = {"segment": segment}
            for metric in metrics:
                idx = segment_names.index(segment)
                row[metric] = metric_values[metric][idx]
            plot_data.append(row)
        
        return {
            "success": True,
            "cohort_id": cohort_id,
            "grouped_by": group_by,
            "segments": segment_names,
            "metrics": metrics,
            "metric_labels": {m: metric_labels.get(m, m) for m in metrics},
            "plot_data": plot_data,
            "chart_data": metric_values,  # Raw values by metric
            "execution_time": profile_data.get("execution_time_seconds", 0),
            "message": "✓ Data ready for plotting. Use the plot_data array or chart_data dict to create visualizations."
        }
        
    except Exception as e:
        import traceback
        return {
            "error": f"Failed to generate plot data: {str(e)}",
            "details": traceback.format_exc()
        }


@mcp.tool()
def filter_card_accounts(
    province: Optional[str] = None,
    min_bureau_score: Optional[int] = None,
    max_bureau_score: Optional[int] = None,
    card_type: Optional[str] = None,
    channel: Optional[str] = None,
    min_credit_limit: Optional[float] = None,
    max_credit_limit: Optional[float] = None,
    min_apr: Optional[float] = None,
    max_apr: Optional[float] = None,
    promo_flag: Optional[bool] = None,
    co_branded: Optional[bool] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> dict:
    """
    Filter credit card accounts by various criteria and return the matching account IDs.
    
    This tool is designed to help create comparison cohorts by providing lists of
    account IDs that match specific criteria (e.g., by credit band, province, channel, etc.)
    
    Args:
        province: Filter by province (ON, QC, BC, etc.) - joins with client data
        min_bureau_score: Minimum bureau score at origination
        max_bureau_score: Maximum bureau score at origination
        card_type: Card type filter (rewards, basic, premium, etc.)
        channel: Origination channel (online, branch, phone, etc.)
        min_credit_limit: Minimum initial credit limit
        max_credit_limit: Maximum initial credit limit
        min_apr: Minimum APR
        max_apr: Maximum APR
        promo_flag: Filter by promotional flag (True/False)
        co_branded: Filter by co-branded flag (True/False)
        start_date: Start date for origination (YYYY-MM-DD)
        end_date: End date for origination (YYYY-MM-DD)
    
    Returns:
        Dictionary with matching account IDs and summary statistics
        
    Example:
        filter_card_accounts(
            province="BC",
            min_bureau_score=740,
            card_type="rewards"
        )
        Returns BC rewards card accounts with bureau score 740+
    """
    # Load all card originations
    all_cards = load_card_originations()
    
    # If province filter is specified, need to join with client data
    if province:
        table = pq.read_table(CLIENTS_FILE)
        df = table.to_pandas()
        clients = {row['client_id']: row.to_dict() for _, row in df.iterrows()}
    
    # Apply filters
    matching_accounts = []
    matching_data = []
    
    for card in all_cards:
        # Province filter (requires client lookup)
        if province:
            client = clients.get(card['client_id'])
            if not client or client['province'] != province:
                continue
        
        # Bureau score filters
        bureau_score = int(card['origination_bureau_score'])
        if min_bureau_score and bureau_score < min_bureau_score:
            continue
        if max_bureau_score and bureau_score > max_bureau_score:
            continue
        
        # Card type filter
        if card_type and card['card_type'] != card_type:
            continue
        
        # Channel filter
        if channel and card['channel'] != channel:
            continue
        
        # Credit limit filters
        credit_limit = float(card['initial_credit_limit'])
        if min_credit_limit and credit_limit < min_credit_limit:
            continue
        if max_credit_limit and credit_limit > max_credit_limit:
            continue
        
        # APR filters
        apr = float(card['origination_apr'])
        if min_apr and apr < min_apr:
            continue
        if max_apr and apr > max_apr:
            continue
        
        # Promo flag filter
        if promo_flag is not None:
            card_promo = card['promo_flag'] == 'True'
            if promo_flag != card_promo:
                continue
        
        # Co-branded filter
        if co_branded is not None:
            card_cobranded = card['co_branded'] == 'True'
            if co_branded != card_cobranded:
                continue
        
        # Date filters
        orig_date = card['origination_date']
        if start_date and orig_date < start_date:
            continue
        if end_date and orig_date > end_date:
            continue
        
        # All filters passed
        matching_accounts.append(card['account_id'])
        matching_data.append(card)
    
    if not matching_accounts:
        return {
            "account_ids": [],
            "count": 0,
            "message": "No accounts match the specified criteria",
            "filters_applied": {
                "province": province,
                "min_bureau_score": min_bureau_score,
                "max_bureau_score": max_bureau_score,
                "card_type": card_type,
                "channel": channel,
                "min_credit_limit": min_credit_limit,
                "max_credit_limit": max_credit_limit,
                "min_apr": min_apr,
                "max_apr": max_apr,
                "promo_flag": promo_flag,
                "co_branded": co_branded,
                "start_date": start_date,
                "end_date": end_date
            }
        }
    
    # Calculate summary statistics
    avg_bureau_score = sum(int(c['origination_bureau_score']) for c in matching_data) / len(matching_data)
    avg_credit_limit = sum(float(c['initial_credit_limit']) for c in matching_data) / len(matching_data)
    avg_apr = sum(float(c['origination_apr']) for c in matching_data) / len(matching_data)
    
    # Count distributions
    card_type_dist = {}
    channel_dist = {}
    for card in matching_data:
        card_type_dist[card['card_type']] = card_type_dist.get(card['card_type'], 0) + 1
        channel_dist[card['channel']] = channel_dist.get(card['channel'], 0) + 1
    
    return {
        "account_ids": matching_accounts,
        "count": len(matching_accounts),
        "filters_applied": {
            "province": province,
            "min_bureau_score": min_bureau_score,
            "max_bureau_score": max_bureau_score,
            "card_type": card_type,
            "channel": channel,
            "min_credit_limit": min_credit_limit,
            "max_credit_limit": max_credit_limit,
            "min_apr": min_apr,
            "max_apr": max_apr,
            "promo_flag": promo_flag,
            "co_branded": co_branded,
            "start_date": start_date,
            "end_date": end_date
        },
        "summary_statistics": {
            "average_bureau_score": round(avg_bureau_score, 0),
            "average_credit_limit": round(avg_credit_limit, 2),
            "average_apr": round(avg_apr, 2),
            "card_type_distribution": card_type_dist,
            "channel_distribution": channel_dist
        },
        "sample_accounts": matching_accounts[:5],
        "message": f"Found {len(matching_accounts)} card accounts matching your criteria"
    }


@mcp.tool()
def batch_filter_card_accounts(
    province: Optional[str] = None,
    filter_groups: Optional[List[dict]] = None
) -> dict:
    """
    Filter card accounts into multiple groups in a single call (e.g., by credit band).
    This is much more efficient than calling filter_card_accounts multiple times.
    
    **Use this when creating comparison cohorts by credit band or other segmentation.**
    
    Args:
        province: Optional province filter to apply to all groups
        filter_groups: List of filter configurations, each with:
            - name: Group name (e.g., "Superprime", "Prime", "Subprime")
            - min_bureau_score: Optional minimum bureau score
            - max_bureau_score: Optional maximum bureau score
            - card_type: Optional card type filter
            - channel: Optional channel filter
            - min_credit_limit: Optional minimum credit limit
            - max_credit_limit: Optional maximum credit limit
            - (any other filter_card_accounts parameters)
    
    Returns:
        Dictionary with results for each filter group:
        - groups: List of group results, each containing:
            - group_name: Name of the group
            - account_ids: List of matching account IDs
            - account_count: Number of accounts
            - summary_statistics: Aggregated metrics
        - total_accounts: Total unique accounts across all groups
        - overlap_info: Information about accounts in multiple groups
    
    Example:
        # Filter Ontario cards by credit band in one call:
        result = batch_filter_card_accounts(
            province="ON",
            filter_groups=[
                {"name": "Superprime", "min_bureau_score": 740},
                {"name": "Prime", "min_bureau_score": 660, "max_bureau_score": 739},
                {"name": "Subprime", "max_bureau_score": 659}
            ]
        )
        
        # Access results:
        for group in result['groups']:
            print(f"{group['group_name']}: {group['account_count']} accounts")
    """
    if not filter_groups:
        return {"error": "Must provide filter_groups parameter"}
    
    group_results = []
    all_account_ids = set()
    account_group_membership = {}  # Track which groups each account belongs to
    
    for group_config in filter_groups:
        group_name = group_config.get('name', 'Unnamed Group')
        
        # Extract filter parameters
        filters = {
            'province': province,
            'min_bureau_score': group_config.get('min_bureau_score'),
            'max_bureau_score': group_config.get('max_bureau_score'),
            'card_type': group_config.get('card_type'),
            'channel': group_config.get('channel'),
            'min_credit_limit': group_config.get('min_credit_limit'),
            'max_credit_limit': group_config.get('max_credit_limit'),
            'min_apr': group_config.get('min_apr'),
            'max_apr': group_config.get('max_apr'),
            'promo_flag': group_config.get('promo_flag'),
            'co_branded': group_config.get('co_branded'),
            'start_date': group_config.get('start_date'),
            'end_date': group_config.get('end_date')
        }
        
        # Call filter_card_accounts (without .fn since we're in the same module)
        # We need to reconstruct the logic here to avoid the decorator
        all_cards = load_card_originations()
        
        # If province filter is specified, need to join with client data
        if province:
            table = pq.read_table(CLIENTS_FILE)
            df = table.to_pandas()
            clients = {row['client_id']: row.to_dict() for _, row in df.iterrows()}
        
        matching_accounts = []
        matching_data = []
        
        for card in all_cards:
            # Province filter
            if province:
                client = clients.get(card['client_id'])
                if not client or client['province'] != province:
                    continue
            
            # Bureau score filters
            bureau_score = int(card['origination_bureau_score'])
            if filters['min_bureau_score'] and bureau_score < filters['min_bureau_score']:
                continue
            if filters['max_bureau_score'] and bureau_score > filters['max_bureau_score']:
                continue
            
            # Card type filter
            if filters['card_type'] and card['card_type'] != filters['card_type']:
                continue
            
            # Channel filter
            if filters['channel'] and card['channel'] != filters['channel']:
                continue
            
            # Credit limit filters
            credit_limit = float(card['initial_credit_limit'])
            if filters['min_credit_limit'] and credit_limit < filters['min_credit_limit']:
                continue
            if filters['max_credit_limit'] and credit_limit > filters['max_credit_limit']:
                continue
            
            # APR filters
            apr = float(card['origination_apr'])
            if filters['min_apr'] and apr < filters['min_apr']:
                continue
            if filters['max_apr'] and apr > filters['max_apr']:
                continue
            
            # Promo flag filter
            if filters['promo_flag'] is not None:
                card_promo = card['promo_flag'] == 'True'
                if filters['promo_flag'] != card_promo:
                    continue
            
            # Co-branded filter
            if filters['co_branded'] is not None:
                card_cobranded = card['co_branded'] == 'True'
                if filters['co_branded'] != card_cobranded:
                    continue
            
            # Date filters
            orig_date = card['origination_date']
            if filters['start_date'] and orig_date < filters['start_date']:
                continue
            if filters['end_date'] and orig_date > filters['end_date']:
                continue
            
            # All filters passed
            matching_accounts.append(card['account_id'])
            matching_data.append(card)
        
        # Calculate summary statistics
        if matching_data:
            avg_bureau_score = sum(int(c['origination_bureau_score']) for c in matching_data) / len(matching_data)
            avg_credit_limit = sum(float(c['initial_credit_limit']) for c in matching_data) / len(matching_data)
            avg_apr = sum(float(c['origination_apr']) for c in matching_data) / len(matching_data)
            
            summary = {
                "average_bureau_score": round(avg_bureau_score, 1),
                "average_credit_limit": round(avg_credit_limit, 2),
                "average_apr": round(avg_apr, 2)
            }
        else:
            summary = {}
        
        # Track account membership
        for account_id in matching_accounts:
            if account_id not in account_group_membership:
                account_group_membership[account_id] = []
            account_group_membership[account_id].append(group_name)
            all_account_ids.add(account_id)
        
        group_results.append({
            "group_name": group_name,
            "account_ids": matching_accounts,
            "account_count": len(matching_accounts),
            "filters_applied": {k: v for k, v in filters.items() if v is not None},
            "summary_statistics": summary
        })
    
    # Calculate overlap
    overlapping_accounts = {aid: groups for aid, groups in account_group_membership.items() if len(groups) > 1}
    
    return {
        "groups": group_results,
        "total_groups": len(group_results),
        "total_unique_accounts": len(all_account_ids),
        "overlapping_accounts_count": len(overlapping_accounts),
        "overlapping_accounts": overlapping_accounts if len(overlapping_accounts) <= 10 else f"{len(overlapping_accounts)} accounts in multiple groups (too many to list)",
        "message": f"Filtered into {len(group_results)} groups with {len(all_account_ids)} total unique accounts"
    }


def _get_card_origination_profile_for_comparison_cohort_internal(cohort_id: str):
    """
    Internal function to get card origination profiles for all segments in a comparison cohort.
    Similar to mortgage bulk profiling tool.
    """
    from client_cohort_server import _get_cohort_segments_internal
    
    # Get segments for this cohort
    segments_result = _get_cohort_segments_internal(cohort_id)
    segments_list = segments_result.get('segments', [])
    
    # Load all card originations
    all_cards = load_card_originations()
    
    # Index cards by account_id
    cards_by_account = {c['account_id']: c for c in all_cards}
    
    # Build profile for each segment
    segment_profiles = []
    
    for segment_info in segments_list:
        segment_name = segment_info['segment_name']
        account_ids = segment_info['account_ids']
        filters = segment_info.get('filters', {})
        
        # Get origination data for accounts in this segment
        segment_cards = [cards_by_account[aid] for aid in account_ids if aid in cards_by_account]
        
        if not segment_cards:
            segment_profiles.append({
                "segment_name": segment_name,
                "account_count": 0,
                "error": "No origination data found for accounts in this segment"
            })
            continue
        
        # Calculate metrics
        bureau_scores = [int(c['origination_bureau_score']) for c in segment_cards]
        dtis = [float(c['origination_dti']) for c in segment_cards]
        credit_limits = [float(c['initial_credit_limit']) for c in segment_cards]
        aprs = [float(c['origination_apr']) for c in segment_cards]
        
        # Card type distribution
        card_type_dist = {}
        for card in segment_cards:
            card_type = card['card_type']
            card_type_dist[card_type] = card_type_dist.get(card_type, 0) + 1
        
        # Promotional rate distribution
        promo_dist = {}
        for card in segment_cards:
            promo = card['promo_flag']
            promo_dist[promo] = promo_dist.get(promo, 0) + 1
        
        # Channel distribution
        channel_dist = {}
        for card in segment_cards:
            channel = card['channel']
            channel_dist[channel] = channel_dist.get(channel, 0) + 1
        
        total_accounts = len(segment_cards)
        
        segment_profiles.append({
            "segment_name": segment_name,
            "filters": filters,
            "account_count": total_accounts,
            "bureau_score": {
                "avg": round(sum(bureau_scores) / len(bureau_scores), 1),
                "min": min(bureau_scores),
                "max": max(bureau_scores),
                "median": sorted(bureau_scores)[len(bureau_scores) // 2]
            },
            "dti": {
                "avg": round(sum(dtis) / len(dtis), 2),
                "min": round(min(dtis), 2),
                "max": round(max(dtis), 2),
                "median": round(sorted(dtis)[len(dtis) // 2], 2)
            },
            "credit_limit": {
                "avg": round(sum(credit_limits) / len(credit_limits), 0),
                "min": round(min(credit_limits), 0),
                "max": round(max(credit_limits), 0),
                "median": round(sorted(credit_limits)[len(credit_limits) // 2], 0)
            },
            "apr": {
                "avg": round(sum(aprs) / len(aprs), 2),
                "min": round(min(aprs), 2),
                "max": round(max(aprs), 2),
                "median": round(sorted(aprs)[len(aprs) // 2], 2)
            },
            "card_type_distribution": card_type_dist,
            "promotional_rate_distribution": promo_dist,
            "channel_distribution": channel_dist
        })
    
    return {
        "cohort_id": cohort_id,
        "total_segments": len(segment_profiles),
        "segments": segment_profiles
    }


@mcp.tool()
def get_card_origination_profile_for_comparison_cohort(cohort_id: str) -> dict:
    """
    Get comprehensive card origination profiles for all segments in a comparison cohort.
    
    This tool analyzes card origination characteristics for each segment defined in a comparison cohort,
    returning detailed metrics including credit scores, DTI, credit limits, APRs, and distributions.
    
    **Use this tool instead of calling load_card_originations() individually for each account.**
    This eliminates the need for thousands of API calls when analyzing large cohorts.
    
    Args:
        cohort_id: The comparison cohort identifier (e.g., "cohort_cmp_20241206_123456")
    
    Returns:
        Dictionary containing:
        - cohort_id: The cohort identifier
        - total_segments: Number of segments analyzed
        - segments: List of segment profiles, each containing:
            - segment_name: Name of the segment
            - account_count: Number of accounts in segment
            - bureau_score: {avg, min, max, median}
            - dti: {avg, min, max, median}
            - credit_limit: {avg, min, max, median}
            - apr: {avg, min, max, median}
            - card_type_distribution: Count by card type
            - promotional_rate_distribution: Count by promo flag
            - channel_distribution: Count by origination channel
    
    Example:
        # Get origination profiles for Ontario credit card cohort by credit band
        profiles = get_card_origination_profile_for_comparison_cohort(
            cohort_id="cohort_cmp_20241206_123456"
        )
        
        # Access segment data
        for segment in profiles['segments']:
            print(f"{segment['segment_name']}: {segment['account_count']} accounts")
            print(f"  Avg Bureau Score: {segment['bureau_score']['avg']:.1f}")
            print(f"  Avg Credit Limit: ${segment['credit_limit']['avg']:,.2f}")
    """
    return _get_card_origination_profile_for_comparison_cohort_internal(cohort_id)


if __name__ == "__main__":
    mcp.run()
