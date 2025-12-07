"""
Mortgage Origination MCP Server
Provides tools for accessing mortgage origination data and drivers.
Uses Parquet files for better performance.
"""

import csv
import pyarrow.parquet as pq
from pathlib import Path
from typing import Optional, List
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Mortgage Origination Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
MORT_ORIG_FILE = DATA_DIR / "mortgage_origination_drivers.parquet"


def load_mortgage_originations(account_id: Optional[str] = None, client_id: Optional[str] = None):
    """Load mortgage origination data from Parquet file."""
    # Read Parquet file
    table = pq.read_table(MORT_ORIG_FILE)
    df = table.to_pandas()
    
    # Apply filters
    if account_id:
        df = df[df['account_id'] == account_id]
    if client_id:
        df = df[df['client_id'] == client_id]
    
    return df.to_dict('records')


@mcp.tool()
def describe_mortgage_origination_schema() -> dict:
    """
    Returns field definitions for mortgage_origination_drivers table.
    
    Returns:
        Dictionary containing schema information for mortgage origination fields
    """
    schema = {
        "table_name": "mortgage_origination_drivers",
        "fields": [
            {"name": "account_id", "type": "VARCHAR(20)", "description": "Unique account identifier"},
            {"name": "client_id", "type": "VARCHAR(20)", "description": "Client who owns the account"},
            {"name": "origination_date", "type": "DATE", "description": "Date mortgage was originated"},
            {"name": "property_type", "type": "VARCHAR(30)", "description": "Single Family, Condo, Multi-Family, Townhouse"},
            {"name": "occupancy", "type": "VARCHAR(30)", "description": "Owner Occupied, Investment, Second Home"},
            {"name": "loan_amount", "type": "DECIMAL(12,2)", "description": "Original loan amount"},
            {"name": "property_value", "type": "DECIMAL(12,2)", "description": "Property value at origination"},
            {"name": "ltv_ratio", "type": "DECIMAL(5,2)", "description": "Loan-to-value ratio at origination"},
            {"name": "origination_rate", "type": "DECIMAL(5,2)", "description": "Interest rate at origination"},
            {"name": "loan_term_months", "type": "INT", "description": "Loan term in months (180, 240, 300, 360)"},
            {"name": "loan_purpose", "type": "VARCHAR(30)", "description": "Purchase, Refinance, Cash-Out Refi"},
            {"name": "first_time_buyer", "type": "BOOLEAN", "description": "Whether first-time homebuyer"},
            {"name": "newcomer_to_canada", "type": "BOOLEAN", "description": "Whether newcomer to Canada"},
            {"name": "origination_bureau_score", "type": "INT", "description": "Bureau score at origination"},
            {"name": "origination_dti", "type": "DECIMAL(5,2)", "description": "Debt-to-income ratio at origination"},
            {"name": "province_or_state", "type": "VARCHAR(30)", "description": "Property province"},
            {"name": "postal_code_fsa", "type": "VARCHAR(10)", "description": "First 3 characters of postal code"}
        ],
        "row_count": 3000
    }
    return schema


@mcp.tool()
def get_mortgage_origination_by_account(account_id: str) -> dict:
    """
    Retrieves origination details for a single mortgage account by account_id.
    
    Args:
        account_id: The unique account identifier (e.g., 'M00001')
    
    Returns:
        Dictionary containing all origination attributes for the account
    """
    data = load_mortgage_originations(account_id=account_id)
    
    if not data:
        return {
            "error": f"Account {account_id} not found"
        }
    
    return {
        "account": data[0],
        "retrieved_at": "2024-12-06"
    }


@mcp.tool()
def get_mortgage_originations_by_client(client_id: str) -> dict:
    """
    Returns all mortgage accounts for a client with origination attributes.
    
    Args:
        client_id: The unique client identifier (e.g., 'C00001')
    
    Returns:
        List of all mortgage accounts and their origination details for the client
    """
    data = load_mortgage_originations(client_id=client_id)
    
    if not data:
        return {
            "error": f"No mortgage accounts found for client {client_id}"
        }
    
    return {
        "client_id": client_id,
        "account_count": len(data),
        "accounts": data
    }


@mcp.tool()
def get_mortgage_origination_summary(
    property_type: Optional[str] = None,
    occupancy: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> dict:
    """
    Returns origination statistics for filtered mortgage accounts.
    
    Args:
        property_type: Filter by property type (Single Family, Condo, Multi-Family, Townhouse)
        occupancy: Filter by occupancy (Owner Occupied, Investment, Second Home)
        start_date: Filter by origination date start (YYYY-MM-DD)
        end_date: Filter by origination date end (YYYY-MM-DD)
    
    Returns:
        Summary statistics including loan count, avg amount, LTV, rate, property type mix
    """
    data = load_mortgage_originations()
    
    # Apply filters
    filtered_data = []
    for row in data:
        if property_type and row['property_type'] != property_type:
            continue
        if occupancy and row['occupancy'] != occupancy:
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
                "property_type": property_type,
                "occupancy": occupancy,
                "start_date": start_date,
                "end_date": end_date
            }
        }
    
    # Calculate statistics
    loan_amounts = [float(row['loan_amount']) for row in filtered_data]
    ltv_ratios = [float(row['ltv_ratio']) for row in filtered_data]
    rates = [float(row['origination_rate']) for row in filtered_data]
    bureau_scores = [int(row['origination_bureau_score']) for row in filtered_data]
    
    property_counts = {}
    occupancy_counts = {}
    first_time_buyer_count = 0
    
    for row in filtered_data:
        property_counts[row['property_type']] = property_counts.get(row['property_type'], 0) + 1
        occupancy_counts[row['occupancy']] = occupancy_counts.get(row['occupancy'], 0) + 1
        if row['first_time_buyer'] == 'True':
            first_time_buyer_count += 1
    
    return {
        "total_mortgages": len(filtered_data),
        "filters_applied": {
            "property_type": property_type,
            "occupancy": occupancy,
            "start_date": start_date,
            "end_date": end_date
        },
        "average_loan_amount": round(sum(loan_amounts) / len(loan_amounts), 2),
        "average_ltv": round(sum(ltv_ratios) / len(ltv_ratios), 2),
        "average_rate": round(sum(rates) / len(rates), 2),
        "average_bureau_score": round(sum(bureau_scores) / len(bureau_scores), 0),
        "property_type_distribution": property_counts,
        "occupancy_distribution": occupancy_counts,
        "first_time_buyer_rate": round(first_time_buyer_count / len(filtered_data) * 100, 1)
    }


@mcp.tool()
def filter_mortgage_accounts(
    province: Optional[str] = None,
    min_bureau_score: Optional[int] = None,
    max_bureau_score: Optional[int] = None,
    property_type: Optional[str] = None,
    occupancy: Optional[str] = None,
    min_loan_amount: Optional[float] = None,
    max_loan_amount: Optional[float] = None,
    min_ltv: Optional[float] = None,
    max_ltv: Optional[float] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> dict:
    """
    Filter mortgage accounts by various criteria and return the matching account IDs.
    
    This tool is designed to help create comparison cohorts by providing lists of
    account IDs that match specific criteria (e.g., by credit band, province, etc.)
    
    Args:
        province: Filter by property province (ON, QC, BC, etc.) from province_or_state field
        min_bureau_score: Minimum bureau score at origination
        max_bureau_score: Maximum bureau score at origination
        property_type: Property type filter (single_family, condo, etc.)
        occupancy: Occupancy filter (owner_occupied, investment)
        min_loan_amount: Minimum loan amount
        max_loan_amount: Maximum loan amount
        min_ltv: Minimum LTV ratio
        max_ltv: Maximum LTV ratio
        start_date: Start date for origination (YYYY-MM-DD)
        end_date: End date for origination (YYYY-MM-DD)
    
    Returns:
        Dictionary with matching account IDs and summary statistics
        
    Example:
        filter_mortgage_accounts(
            province="BC",
            min_bureau_score=740
        )
        Returns BC mortgage accounts with bureau score 740+ (filters by property location)
    """
    # Load all mortgage originations
    all_mortgages = load_mortgage_originations()
    
    # Apply filters
    matching_accounts = []
    matching_data = []
    
    for mort in all_mortgages:
        # Province filter (uses property's province from mortgage record)
        if province and mort.get('province_or_state') != province:
            continue
        
        # Bureau score filters
        bureau_score = int(mort['origination_bureau_score'])
        if min_bureau_score and bureau_score < min_bureau_score:
            continue
        if max_bureau_score and bureau_score > max_bureau_score:
            continue
        
        # Property type filter
        if property_type and mort['property_type'] != property_type:
            continue
        
        # Occupancy filter
        if occupancy and mort['occupancy'] != occupancy:
            continue
        
        # Loan amount filters
        if min_loan_amount or max_loan_amount:
            loan_amount = float(mort['loan_amount'])
            if min_loan_amount and loan_amount < min_loan_amount:
                continue
            if max_loan_amount and loan_amount > max_loan_amount:
                continue
        
        # LTV filters
        if min_ltv or max_ltv:
            ltv = float(mort['ltv_ratio'])
            if min_ltv and ltv < min_ltv:
                continue
            if max_ltv and ltv > max_ltv:
                continue
        
        # Date filters
        orig_date = mort['origination_date']
        if start_date and orig_date < start_date:
            continue
        if end_date and orig_date > end_date:
            continue
        
        # All filters passed
        matching_accounts.append(mort['account_id'])
        matching_data.append(mort)
    
    if not matching_accounts:
        return {
            "account_ids": [],
            "count": 0,
            "message": "No accounts match the specified criteria",
            "filters_applied": {
                "province": province,
                "min_bureau_score": min_bureau_score,
                "max_bureau_score": max_bureau_score,
                "property_type": property_type,
                "occupancy": occupancy,
                "min_loan_amount": min_loan_amount,
                "max_loan_amount": max_loan_amount,
                "min_ltv": min_ltv,
                "max_ltv": max_ltv,
                "start_date": start_date,
                "end_date": end_date
            }
        }
    
    # Calculate summary statistics
    avg_bureau_score = sum(int(m['origination_bureau_score']) for m in matching_data) / len(matching_data)
    avg_loan_amount = sum(float(m['loan_amount']) for m in matching_data) / len(matching_data)
    avg_ltv = sum(float(m['ltv_ratio']) for m in matching_data) / len(matching_data)
    
    return {
        "account_ids": matching_accounts,
        "total_matching": len(matching_accounts),
        "count": len(matching_accounts),
        "filters_applied": {
            "province": province,
            "min_bureau_score": min_bureau_score,
            "max_bureau_score": max_bureau_score,
            "property_type": property_type,
            "occupancy": occupancy,
            "min_loan_amount": min_loan_amount,
            "max_loan_amount": max_loan_amount,
            "min_ltv": min_ltv,
            "max_ltv": max_ltv,
            "start_date": start_date,
            "end_date": end_date
        },
        "summary_statistics": {
            "average_bureau_score": round(avg_bureau_score, 0),
            "average_loan_amount": round(avg_loan_amount, 2),
            "average_ltv": round(avg_ltv, 2)
        },
        "sample_accounts": matching_accounts[:5],
        "message": f"Found {len(matching_accounts)} mortgage accounts matching your criteria"
    }


@mcp.tool()
def batch_filter_mortgage_accounts(
    province: Optional[str] = None,
    property_type: Optional[str] = None,
    occupancy: Optional[str] = None,
    filter_groups: Optional[List[dict]] = None
) -> dict:
    """
    Filter mortgage accounts into multiple groups in a single call (e.g., by credit band).
    This is much more efficient than calling filter_mortgage_accounts multiple times.
    
    **Use this when creating comparison cohorts by credit band or other segmentation.**
    
    Args:
        province: Optional province filter to apply to all groups
        property_type: Optional property type filter to apply to all groups
        occupancy: Optional occupancy filter to apply to all groups
        filter_groups: List of filter configurations, each with:
            - name: Group name (e.g., "Superprime", "Prime", "Subprime")
            - min_bureau_score: Optional minimum bureau score
            - max_bureau_score: Optional maximum bureau score
            - min_loan_amount: Optional minimum loan amount
            - max_loan_amount: Optional maximum loan amount
            - min_ltv: Optional minimum LTV
            - max_ltv: Optional maximum LTV
            - (any other filter_mortgage_accounts parameters)
    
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
        # Filter BC mortgages by credit band in one call:
        result = batch_filter_mortgage_accounts(
            province="BC",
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
    
    # Load all mortgage originations
    all_mortgages = load_mortgage_originations()
    
    for group_config in filter_groups:
        group_name = group_config.get('name', 'Unnamed Group')
        
        # Extract filter parameters (use group-specific or common parameters)
        filters = {
            'province': group_config.get('province', province),
            'property_type': group_config.get('property_type', property_type),
            'occupancy': group_config.get('occupancy', occupancy),
            'min_bureau_score': group_config.get('min_bureau_score'),
            'max_bureau_score': group_config.get('max_bureau_score'),
            'min_loan_amount': group_config.get('min_loan_amount'),
            'max_loan_amount': group_config.get('max_loan_amount'),
            'min_ltv': group_config.get('min_ltv'),
            'max_ltv': group_config.get('max_ltv'),
            'start_date': group_config.get('start_date'),
            'end_date': group_config.get('end_date')
        }
        
        matching_accounts = []
        matching_data = []
        
        for mort in all_mortgages:
            # Province filter (from property, not client)
            if filters['province'] and mort.get('province_or_state') != filters['province']:
                continue
            
            # Property type filter
            if filters['property_type'] and mort.get('property_type') != filters['property_type']:
                continue
            
            # Occupancy filter
            if filters['occupancy'] and mort.get('occupancy_type') != filters['occupancy']:
                continue
            
            # Bureau score filters
            bureau_score = int(mort['origination_bureau_score'])
            if filters['min_bureau_score'] and bureau_score < filters['min_bureau_score']:
                continue
            if filters['max_bureau_score'] and bureau_score > filters['max_bureau_score']:
                continue
            
            # Loan amount filters
            loan_amount = float(mort['loan_amount'])
            if filters['min_loan_amount'] and loan_amount < filters['min_loan_amount']:
                continue
            if filters['max_loan_amount'] and loan_amount > filters['max_loan_amount']:
                continue
            
            # LTV filters
            ltv = float(mort['ltv_ratio'])
            if filters['min_ltv'] and ltv < filters['min_ltv']:
                continue
            if filters['max_ltv'] and ltv > filters['max_ltv']:
                continue
            
            # Date filters
            orig_date = mort['origination_date']
            if filters['start_date'] and orig_date < filters['start_date']:
                continue
            if filters['end_date'] and orig_date > filters['end_date']:
                continue
            
            # All filters passed
            matching_accounts.append(mort['account_id'])
            matching_data.append(mort)
        
        # Calculate summary statistics
        if matching_data:
            avg_bureau_score = sum(int(m['origination_bureau_score']) for m in matching_data) / len(matching_data)
            avg_loan_amount = sum(float(m['loan_amount']) for m in matching_data) / len(matching_data)
            avg_ltv = sum(float(m['ltv_ratio']) for m in matching_data) / len(matching_data)
            
            summary = {
                "average_bureau_score": round(avg_bureau_score, 0),
                "average_loan_amount": round(avg_loan_amount, 2),
                "average_ltv": round(avg_ltv, 2)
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


@mcp.tool()
def get_mortgage_origination_profile_by_cohort_segments(cohort_id: str) -> dict:
    """
    Generate comprehensive origination profiles for each segment in a comparison cohort.
    
    This tool automatically aggregates origination metrics across all mortgage accounts
    in each segment of a comparison cohort, saving you from making hundreds of individual
    API calls.
    
    Args:
        cohort_id: The comparison cohort ID (e.g., 'cohort_cmp_20251206_232337')
    
    Returns:
        Dictionary with origination profiles for each segment including:
        - Property type distribution
        - Occupancy distribution
        - Loan purpose distribution
        - Bureau score statistics
        - DTI statistics
        - Loan amount statistics
        - LTV statistics
        - First-time buyer percentage
        - Newcomer percentage
    
    Example:
        get_mortgage_origination_profile_by_cohort_segments(
            cohort_id="cohort_cmp_20251206_232337"
        )
        Returns detailed origination profiles for each segment in the cohort
    """
    from cohort_utils import resolve_comparison_cohort_segments
    
    # Resolve the cohort to get segments with account IDs
    segments_data = resolve_comparison_cohort_segments(cohort_id)
    
    if not segments_data:
        return {
            "error": f"Cohort {cohort_id} not found or has no segments"
        }
    
    # Load all mortgage originations
    all_mortgages = load_mortgage_originations()
    mortgage_by_account = {m['account_id']: m for m in all_mortgages}
    
    # Profile each segment
    segment_profiles = []
    
    for segment_name, segment_info in segments_data.items():
        account_ids = segment_info['account_ids']
        filters = segment_info.get('filters', {})
        
        # Get origination data for accounts in this segment
        segment_mortgages = [mortgage_by_account[aid] for aid in account_ids if aid in mortgage_by_account]
        
        if not segment_mortgages:
            segment_profiles.append({
                "segment_name": segment_name,
                "account_count": 0,
                "error": "No origination data found for accounts in this segment"
            })
            continue
        
        # Calculate distributions
        property_type_dist = {}
        occupancy_dist = {}
        loan_purpose_dist = {}
        first_time_buyer_count = 0
        newcomer_count = 0
        
        bureau_scores = []
        dti_values = []
        loan_amounts = []
        ltv_values = []
        
        for mort in segment_mortgages:
            # Distributions
            prop_type = mort['property_type']
            property_type_dist[prop_type] = property_type_dist.get(prop_type, 0) + 1
            
            occupancy = mort['occupancy']
            occupancy_dist[occupancy] = occupancy_dist.get(occupancy, 0) + 1
            
            purpose = mort['loan_purpose']
            loan_purpose_dist[purpose] = loan_purpose_dist.get(purpose, 0) + 1
            
            # Flags
            if mort['first_time_buyer'] == 'True':
                first_time_buyer_count += 1
            if mort['newcomer_to_canada'] == 'True':
                newcomer_count += 1
            
            # Numeric metrics
            bureau_scores.append(int(mort['origination_bureau_score']))
            dti_values.append(float(mort['origination_dti']))
            loan_amounts.append(float(mort['loan_amount']))
            ltv_values.append(float(mort['ltv_ratio']))
        
        # Calculate statistics
        total_accounts = len(segment_mortgages)
        
        segment_profiles.append({
            "segment_name": segment_name,
            "filters": filters,
            "account_count": total_accounts,
            "property_type_distribution": {
                k: {"count": v, "percentage": round(v / total_accounts * 100, 1)}
                for k, v in property_type_dist.items()
            },
            "occupancy_distribution": {
                k: {"count": v, "percentage": round(v / total_accounts * 100, 1)}
                for k, v in occupancy_dist.items()
            },
            "loan_purpose_distribution": {
                k: {"count": v, "percentage": round(v / total_accounts * 100, 1)}
                for k, v in loan_purpose_dist.items()
            },
            "bureau_score_stats": {
                "average": round(sum(bureau_scores) / len(bureau_scores), 1),
                "min": min(bureau_scores),
                "max": max(bureau_scores),
                "median": sorted(bureau_scores)[len(bureau_scores) // 2]
            },
            "dti_stats": {
                "average": round(sum(dti_values) / len(dti_values), 3),
                "min": round(min(dti_values), 3),
                "max": round(max(dti_values), 3),
                "median": round(sorted(dti_values)[len(dti_values) // 2], 3)
            },
            "loan_amount_stats": {
                "average": round(sum(loan_amounts) / len(loan_amounts), 2),
                "min": round(min(loan_amounts), 2),
                "max": round(max(loan_amounts), 2),
                "median": round(sorted(loan_amounts)[len(loan_amounts) // 2], 2)
            },
            "ltv_stats": {
                "average": round(sum(ltv_values) / len(ltv_values), 3),
                "min": round(min(ltv_values), 3),
                "max": round(max(ltv_values), 3),
                "median": round(sorted(ltv_values)[len(ltv_values) // 2], 3)
            },
            "first_time_buyer_percentage": round(first_time_buyer_count / total_accounts * 100, 1),
            "newcomer_percentage": round(newcomer_count / total_accounts * 100, 1)
        })
    
    return {
        "cohort_id": cohort_id,
        "total_segments": len(segment_profiles),
        "segments": segment_profiles,
        "message": f"Profiled {sum(s['account_count'] for s in segment_profiles)} mortgage originations across {len(segment_profiles)} segments"
    }


if __name__ == "__main__":
    mcp.run()
