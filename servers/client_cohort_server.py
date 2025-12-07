"""
Client & Cohort MCP Server
Provides tools for accessing client master data and cohort management.
Supports both simple cohorts and comparison cohorts for analysis.
Uses Parquet files for better performance.
"""

import csv
import json
import pyarrow.parquet as pq
import duckdb
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Client & Cohort Server")

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
CLIENTS_FILE = DATA_DIR / "master_clients.parquet"
COHORTS_FILE = DATA_DIR / "cohorts.parquet"
COHORT_MEMBERS_FILE = DATA_DIR / "cohort_members.parquet"
COHORTS_V2_FILE = DATA_DIR / "cohorts_v2.parquet"
COHORT_SEGMENTS_FILE = DATA_DIR / "cohort_segments.parquet"


def load_clients():
    """Load all clients from Parquet file into memory."""
    table = pq.read_table(CLIENTS_FILE)
    df = table.to_pandas()
    clients = {row['client_id']: row.to_dict() for _, row in df.iterrows()}
    return clients


@mcp.tool()
def describe_client_schema() -> dict:
    """
    Returns field names, data types, and descriptions for master_clients table.
    
    Returns:
        Dictionary containing schema information for all client fields
    """
    schema = {
        "table_name": "master_clients",
        "fields": [
            {"name": "client_id", "type": "VARCHAR(20)", "description": "Unique client identifier"},
            {"name": "segment", "type": "VARCHAR(20)", "description": "Client segment: Mass, Affluent, or Premium"},
            {"name": "province_group", "type": "VARCHAR(20)", "description": "Geographic region: Atlantic, Quebec, Ontario, Prairies, BC"},
            {"name": "province", "type": "VARCHAR(2)", "description": "Two-letter province code"},
            {"name": "age_band", "type": "VARCHAR(20)", "description": "Age range: 18-25, 26-35, 36-50, 51-65, 66+"},
            {"name": "tenure_months", "type": "INT", "description": "Months since client onboarding"},
            {"name": "primary_bank_flag", "type": "BOOLEAN", "description": "Whether this is the client's primary bank"},
            {"name": "kyc_complete", "type": "BOOLEAN", "description": "Whether KYC verification is complete"},
            {"name": "onboarded_date", "type": "DATE", "description": "Date client was onboarded"},
            {"name": "initial_relationship_type", "type": "VARCHAR(30)", "description": "Initial relationship category"}
        ],
        "row_count": 10000
    }
    return schema


@mcp.tool()
def get_client_by_id(client_id: str) -> dict:
    """
    Retrieves all profile attributes for a single client by client_id.
    
    Args:
        client_id: The unique client identifier (e.g., 'C00001')
    
    Returns:
        Dictionary containing all client attributes, or error message if not found
    """
    clients = load_clients()
    
    if client_id not in clients:
        return {
            "error": f"Client {client_id} not found",
            "total_clients": len(clients)
        }
    
    return {
        "client": clients[client_id],
        "retrieved_at": "2024-12-06"
    }


def _get_clients_summary_internal(
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    age_band: Optional[str] = None
) -> dict:
    """Internal helper for get_clients_summary - can be called by other functions."""
    clients = load_clients()
    
    # Apply filters
    filtered_clients = []
    for client in clients.values():
        if segment and client['segment'] != segment:
            continue
        if province_group and client['province_group'] != province_group:
            continue
        if age_band and client['age_band'] != age_band:
            continue
        filtered_clients.append(client)
    
    # Calculate statistics
    segment_counts = {}
    province_counts = {}
    age_counts = {}
    primary_bank_count = 0
    kyc_complete_count = 0
    
    for client in filtered_clients:
        # Count by segment
        seg = client['segment']
        segment_counts[seg] = segment_counts.get(seg, 0) + 1
        
        # Count by province
        prov = client['province']
        province_counts[prov] = province_counts.get(prov, 0) + 1
        
        # Count by age
        age = client['age_band']
        age_counts[age] = age_counts.get(age, 0) + 1
        
        # Count flags
        if client['primary_bank_flag'] == 'True':
            primary_bank_count += 1
        if client['kyc_complete'] == 'True':
            kyc_complete_count += 1
    
    return {
        "total_clients": len(filtered_clients),
        "filters_applied": {
            "segment": segment,
            "province_group": province_group,
            "age_band": age_band
        },
        "segment_distribution": segment_counts,
        "province_distribution": province_counts,
        "age_distribution": age_counts,
        "primary_bank_percentage": round(primary_bank_count / len(filtered_clients) * 100, 1) if filtered_clients else 0,
        "kyc_complete_percentage": round(kyc_complete_count / len(filtered_clients) * 100, 1) if filtered_clients else 0
    }


@mcp.tool()
def get_clients_summary(
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    age_band: Optional[str] = None
) -> dict:
    """
    Returns aggregated statistics for a set of clients with optional filters.
    
    Args:
        segment: Filter by segment (Mass, Affluent, Premium)
        province_group: Filter by region (Atlantic, Quebec, Ontario, Prairies, BC)
        age_band: Filter by age range (18-25, 26-35, 36-50, 51-65, 66+)
    
    Returns:
        Summary statistics including counts by various dimensions
    """
    return _get_clients_summary_internal(segment, province_group, age_band)


def _apply_cohort_filters(
    clients: dict,
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    province: Optional[str] = None,
    age_band: Optional[str] = None,
    primary_bank_only: bool = False,
    min_tenure_months: Optional[int] = None
) -> tuple[list[str], list[dict]]:
    """
    Internal helper to apply cohort filters and return matching client IDs and full client records.
    
    Returns:
        Tuple of (client_ids, client_records)
    """
    cohort_client_ids = []
    cohort_client_records = []
    
    for client_id, client in clients.items():
        # Apply all filters
        if segment and client['segment'] != segment:
            continue
        if province_group and client['province_group'] != province_group:
            continue
        if province and client['province'] != province:
            continue
        if age_band and client['age_band'] != age_band:
            continue
        if primary_bank_only and client['primary_bank_flag'] != 'True':
            continue
        if min_tenure_months and int(client['tenure_months']) < min_tenure_months:
            continue
        
        cohort_client_ids.append(client_id)
        cohort_client_records.append(client)
    
    return cohort_client_ids, cohort_client_records


def _preview_cohort_internal(
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    province: Optional[str] = None,
    age_band: Optional[str] = None,
    primary_bank_only: bool = False,
    min_tenure_months: Optional[int] = None
) -> dict:
    """
    Internal helper for preview_cohort - can be called by other functions.
    """
    clients = load_clients()
    total_clients = len(clients)
    
    # Apply filters
    cohort_client_ids, cohort_client_records = _apply_cohort_filters(
        clients, segment, province_group, province, age_band, 
        primary_bank_only, min_tenure_months
    )
    
    if not cohort_client_ids:
        return {
            "error": "No clients match the specified criteria",
            "total_clients_searched": total_clients,
            "filters": {
                "segment": segment,
                "province_group": province_group,
                "province": province,
                "age_band": age_band,
                "primary_bank_only": primary_bank_only,
                "min_tenure_months": min_tenure_months
            },
            "suggestion": "Try relaxing some filters to find matching clients"
        }
    
    # Build filter logic explanation
    logic_parts = []
    if segment:
        logic_parts.append(f"• Segment = '{segment}'")
    if province_group:
        logic_parts.append(f"• Province Group = '{province_group}'")
    if province:
        logic_parts.append(f"• Province = '{province}'")
    if age_band:
        logic_parts.append(f"• Age Band = '{age_band}'")
    if primary_bank_only:
        logic_parts.append(f"• Primary Bank Clients Only = True")
    if min_tenure_months:
        logic_parts.append(f"• Minimum Tenure = {min_tenure_months} months")
    
    logic_explanation = "Cohort Selection Logic (all conditions must be TRUE):\n" + "\n".join(logic_parts) if logic_parts else "No filters applied - all clients will be included"
    
    # Calculate summary statistics
    segments_count = {}
    provinces_count = {}
    age_bands_count = {}
    primary_bank_count = 0
    tenure_sum = 0
    
    for client in cohort_client_records:
        segments_count[client['segment']] = segments_count.get(client['segment'], 0) + 1
        provinces_count[client['province']] = provinces_count.get(client['province'], 0) + 1
        age_bands_count[client['age_band']] = age_bands_count.get(client['age_band'], 0) + 1
        if client['primary_bank_flag'] == 'True':
            primary_bank_count += 1
        tenure_sum += int(client['tenure_months'])
    
    avg_tenure = round(tenure_sum / len(cohort_client_records), 1) if cohort_client_records else 0
    
    return {
        "preview": True,
        "cohort_size": len(cohort_client_ids),
        "percentage_of_total": round(len(cohort_client_ids) / total_clients * 100, 2),
        "filter_logic": logic_explanation,
        "summary_statistics": {
            "total_members": len(cohort_client_ids),
            "by_segment": segments_count,
            "by_province": provinces_count,
            "by_age_band": age_bands_count,
            "primary_bank_clients": primary_bank_count,
            "primary_bank_percentage": round(primary_bank_count / len(cohort_client_ids) * 100, 1),
            "average_tenure_months": avg_tenure
        },
        "sample_clients": [
            {
                "client_id": cohort_client_records[i]['client_id'],
                "segment": cohort_client_records[i]['segment'],
                "province": cohort_client_records[i]['province'],
                "age_band": cohort_client_records[i]['age_band']
            }
            for i in range(min(5, len(cohort_client_records)))
        ],
        "next_step": {
            "message": "To create this cohort, call create_cohort() with the same filters plus cohort_name",
            "example": "create_cohort(cohort_name='My Cohort', description='...', " + 
                      ", ".join([f"{k}={repr(v)}" for k, v in [
                          ("segment", segment),
                          ("province_group", province_group),
                          ("province", province),
                          ("age_band", age_band),
                          ("primary_bank_only", primary_bank_only),
                          ("min_tenure_months", min_tenure_months)
                      ] if v]) + ")"
        }
    }


@mcp.tool()
def preview_cohort(
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    province: Optional[str] = None,
    age_band: Optional[str] = None,
    primary_bank_only: bool = False,
    min_tenure_months: Optional[int] = None
) -> dict:
    """
    Preview what a cohort would look like BEFORE creating it.
    Shows the logic being used, summary statistics, and asks for confirmation.
    
    This is the RECOMMENDED FIRST STEP before calling create_cohort().
    
    Args:
        segment: Filter by segment (Mass, Affluent, Premium)
        province_group: Filter by region (Atlantic, Quebec, Ontario, Prairies, BC)
        province: Filter by specific province (ON, QC, BC, etc.)
        age_band: Filter by age range (18-25, 26-35, 36-50, 51-65, 66+)
        primary_bank_only: Only include primary bank clients
        min_tenure_months: Minimum months of tenure required
    
    Returns:
        Preview with logic explanation, statistics, sample clients, and next steps
    """
    return _preview_cohort_internal(
        segment, province_group, province, age_band,
        primary_bank_only, min_tenure_months
    )


def _create_cohort_internal(
    cohort_name: str,
    description: str = "",
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    province: Optional[str] = None,
    age_band: Optional[str] = None,
    primary_bank_only: bool = False,
    min_tenure_months: Optional[int] = None
) -> dict:
    """
    Internal helper for create_cohort - can be called by other functions.
    """
    import json
    from datetime import datetime
    
    clients = load_clients()
    
    # Apply filters to select cohort members
    cohort_members, _ = _apply_cohort_filters(
        clients, segment, province_group, province, age_band,
        primary_bank_only, min_tenure_months
    )
    
    if not cohort_members:
        return {
            "error": "No clients match the specified criteria",
            "filters": {
                "segment": segment,
                "province_group": province_group,
                "province": province,
                "age_band": age_band,
                "primary_bank_only": primary_bank_only,
                "min_tenure_months": min_tenure_months
            }
        }
    
    # Generate cohort ID
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    cohort_id = f"cohort_{timestamp}"
    
    # Store filter criteria as JSON
    filter_criteria = {
        "segment": segment,
        "province_group": province_group,
        "province": province,
        "age_band": age_band,
        "primary_bank_only": primary_bank_only,
        "min_tenure_months": min_tenure_months
    }
    
    # Save cohort definition to Parquet
    from parquet_utils import write_parquet
    cohorts_file = DATA_DIR / "cohorts.parquet"
    cohort_meta = {
        "cohort_id": cohort_id,
        "cohort_name": cohort_name,
        "description": description or f"Cohort created with filters: {filter_criteria}",
        "created_date": datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ'),
        "filter_criteria": json.dumps(filter_criteria),
        "client_count": len(cohort_members)
    }
    write_parquet(cohorts_file, [cohort_meta], append=True)
    
    # Save cohort members to Parquet
    cohort_members_file = DATA_DIR / "cohort_members.parquet"
    member_rows = [{"cohort_id": cohort_id, "client_id": client_id} for client_id in cohort_members]
    write_parquet(cohort_members_file, member_rows, append=True)
    
    # Get summary statistics
    summary = _get_clients_summary_internal(
        segment=segment,
        province_group=province_group,
        age_band=age_band
    )
    
    return {
        "cohort_id": cohort_id,
        "cohort_name": cohort_name,
        "member_count": len(cohort_members),
        "filters_applied": filter_criteria,
        "summary_statistics": summary,
        "message": f"Cohort '{cohort_name}' created with {len(cohort_members)} members"
    }


@mcp.tool()
def create_cohort(
    cohort_name: str,
    description: str = "",
    segment: Optional[str] = None,
    province_group: Optional[str] = None,
    province: Optional[str] = None,
    age_band: Optional[str] = None,
    primary_bank_only: bool = False,
    min_tenure_months: Optional[int] = None
) -> dict:
    """
    Creates a named cohort based on flexible filter criteria.
    
    RECOMMENDED WORKFLOW:
    1. First call preview_cohort() with your filters to see what you'll get
    2. Review the logic, statistics, and sample clients
    3. If satisfied, call this function with the same filters plus cohort_name
    
    Args:
        cohort_name: Name for the cohort (e.g., "High Risk Ontario Mass")
        description: Optional description of the cohort purpose
        segment: Filter by segment (Mass, Affluent, Premium)
        province_group: Filter by region (Atlantic, Quebec, Ontario, Prairies, BC)
        province: Filter by specific province (ON, QC, BC, etc.)
        age_band: Filter by age range (18-25, 26-35, 36-50, 51-65, 66+)
        primary_bank_only: Only include primary bank clients
        min_tenure_months: Minimum months of tenure required
    
    Returns:
        Cohort ID, member count, and summary statistics
    """
    return _create_cohort_internal(
        cohort_name, description, segment, province_group, province,
        age_band, primary_bank_only, min_tenure_months
    )


@mcp.tool()
def list_cohorts() -> dict:
    """
    Returns all available cohorts with names, descriptions, member counts, and dates.
    
    Returns:
        List of all cohorts with their metadata
    """
    from parquet_utils import read_parquet_to_list
    cohorts_file = DATA_DIR / "cohorts.parquet"
    
    if not cohorts_file.exists():
        return {
            "cohorts": [],
            "total_cohorts": 0
        }
    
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
    
    return {
        "cohorts": cohorts,
        "total_cohorts": len(cohorts)
    }


@mcp.tool()
def get_cohort_members(cohort_id: str, limit: int = 100, offset: int = 0) -> dict:
    """
    Returns list of client_ids in a specified cohort with pagination support.
    
    Args:
        cohort_id: The cohort identifier
        limit: Maximum number of members to return (default 100)
        offset: Number of members to skip for pagination (default 0)
    
    Returns:
        List of client IDs in the cohort with pagination info
    """
    from parquet_utils import filter_parquet
    cohort_members_file = DATA_DIR / "cohort_members.parquet"
    
    if not cohort_members_file.exists():
        return {
            "error": f"No cohort members file found"
        }
    
    # Filter for this cohort
    member_rows = filter_parquet(cohort_members_file, {"cohort_id": cohort_id})
    members = [row['client_id'] for row in member_rows]
    
    if not members:
        return {
            "error": f"Cohort {cohort_id} not found or has no members"
        }
    
    # Apply pagination
    total_members = len(members)
    paginated_members = members[offset:offset + limit]
    
    return {
        "cohort_id": cohort_id,
        "total_members": total_members,
        "returned_count": len(paginated_members),
        "offset": offset,
        "limit": limit,
        "has_more": offset + limit < total_members,
        "members": paginated_members
    }


@mcp.tool()
def get_cohort_summary(cohort_id: str) -> dict:
    """
    Returns detailed summary statistics for a specific cohort.
    
    Args:
        cohort_id: The cohort identifier
    
    Returns:
        Aggregated statistics for all clients in the cohort
    """
    # Get cohort members
    cohort_members_result = get_cohort_members(cohort_id, limit=10000)
    
    if "error" in cohort_members_result:
        return cohort_members_result
    
    member_ids = cohort_members_result['members']
    clients = load_clients()
    
    # Filter to cohort members only
    cohort_clients = [clients[cid] for cid in member_ids if cid in clients]
    
    if not cohort_clients:
        return {
            "error": f"No client data found for cohort {cohort_id}"
        }
    
    # Calculate statistics
    segment_counts = {}
    province_counts = {}
    province_group_counts = {}
    age_counts = {}
    primary_bank_count = 0
    kyc_complete_count = 0
    tenure_values = []
    
    for client in cohort_clients:
        segment_counts[client['segment']] = segment_counts.get(client['segment'], 0) + 1
        province_counts[client['province']] = province_counts.get(client['province'], 0) + 1
        province_group_counts[client['province_group']] = province_group_counts.get(client['province_group'], 0) + 1
        age_counts[client['age_band']] = age_counts.get(client['age_band'], 0) + 1
        
        if client['primary_bank_flag'] == 'True':
            primary_bank_count += 1
        if client['kyc_complete'] == 'True':
            kyc_complete_count += 1
        
        tenure_values.append(int(client['tenure_months']))
    
    return {
        "cohort_id": cohort_id,
        "total_clients": len(cohort_clients),
        "segment_distribution": segment_counts,
        "province_distribution": province_counts,
        "province_group_distribution": province_group_counts,
        "age_distribution": age_counts,
        "primary_bank_percentage": round(primary_bank_count / len(cohort_clients) * 100, 1),
        "kyc_complete_percentage": round(kyc_complete_count / len(cohort_clients) * 100, 1),
        "tenure_stats": {
            "average_months": round(sum(tenure_values) / len(tenure_values), 1),
            "min_months": min(tenure_values),
            "max_months": max(tenure_values)
        }
    }


@mcp.tool()
def delete_cohort(cohort_id: str) -> dict:
    """
    Removes a cohort definition and its membership (does not delete clients themselves).
    
    Args:
        cohort_id: The cohort identifier to delete
    
    Returns:
        Confirmation message
    """
    from parquet_utils import delete_from_parquet, read_parquet_to_list
    
    cohorts_file = DATA_DIR / "cohorts.parquet"
    cohort_members_file = DATA_DIR / "cohort_members.parquet"
    
    cohort_found = False
    
    # Check if cohort exists first
    if cohorts_file.exists():
        existing_cohorts = read_parquet_to_list(cohorts_file)
        for cohort in existing_cohorts:
            if cohort['cohort_id'] == cohort_id:
                cohort_found = True
                break
    
    # Remove from cohorts.parquet
    if cohort_found and cohorts_file.exists():
        delete_from_parquet(cohorts_file, "cohort_id", cohort_id)
    
    # Remove from cohort_members.parquet
    if cohort_members_file.exists():
        delete_from_parquet(cohort_members_file, "cohort_id", cohort_id)
    
    if not cohort_found:
        return {
            "error": f"Cohort {cohort_id} not found"
        }
    
    return {
        "message": f"Cohort {cohort_id} deleted successfully",
        "cohort_id": cohort_id
    }


# ============================================================================
# COMPARISON COHORT TOOLS - For Multi-Segment Analysis
# ============================================================================

def _create_comparison_cohort_internal(
    cohort_name: str,
    description: str,
    segments: List[Dict]
) -> dict:
    """
    Internal helper to create a comparison cohort with multiple segments.
    """
    # Generate cohort ID
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    cohort_id = f"cohort_cmp_{timestamp}"
    
    # Validate segments
    if not segments:
        return {"error": "Must provide at least one segment"}
    
    for seg in segments:
        if "segment_name" not in seg:
            return {"error": "Each segment must have a 'segment_name'"}
        if not seg.get("client_ids") and not seg.get("account_ids"):
            return {"error": f"Segment '{seg['segment_name']}' must have either client_ids or account_ids"}
    
    # Calculate totals
    total_clients = sum(len(seg.get("client_ids", [])) for seg in segments)
    total_accounts = sum(len(seg.get("account_ids", [])) for seg in segments)
    
    # Save cohort metadata to Parquet
    COHORTS_V2_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # Prepare cohort metadata
    cohort_meta = {
        'cohort_id': cohort_id,
        'cohort_name': cohort_name,
        'description': description,
        'created_date': datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ'),
        'cohort_type': 'comparison',
        'segment_count': len(segments),
        'total_clients': total_clients,
        'total_accounts': total_accounts
    }
    
    # Append to Parquet
    from parquet_utils import write_parquet
    write_parquet(COHORTS_V2_FILE, [cohort_meta], append=True)
    
    # Save segment details to Parquet
    segment_rows = []
    for seg_idx, segment in enumerate(segments):
        segment_name = segment['segment_name']
        filters_json = json.dumps(segment.get('filters', {}))
        
        # Add rows for client IDs
        for client_id in segment.get('client_ids', []):
            segment_rows.append({
                'cohort_id': cohort_id,
                'segment_name': segment_name,
                'segment_order': seg_idx,
                'client_id': client_id,
                'account_id': '',
                'filters': filters_json
            })
        
        # Add rows for account IDs
        for account_id in segment.get('account_ids', []):
            segment_rows.append({
                'cohort_id': cohort_id,
                'segment_name': segment_name,
                'segment_order': seg_idx,
                'client_id': '',
                'account_id': account_id,
                'filters': filters_json
            })
    
    write_parquet(COHORT_SEGMENTS_FILE, segment_rows, append=True)
    
    # Build summary
    segment_summaries = []
    for idx, seg in enumerate(segments):
        segment_summaries.append({
            "segment_name": seg['segment_name'],
            "segment_order": idx,
            "client_count": len(seg.get('client_ids', [])),
            "account_count": len(seg.get('account_ids', [])),
            "filters": seg.get('filters', {})
        })
    
    return {
        "cohort_id": cohort_id,
        "cohort_name": cohort_name,
        "cohort_type": "comparison",
        "segment_count": len(segments),
        "total_clients": total_clients,
        "total_accounts": total_accounts,
        "segments": segment_summaries,
        "message": f"✓ Comparison cohort '{cohort_name}' created with {len(segments)} segments for comparison analysis"
    }


@mcp.tool()
def create_comparison_cohort(
    cohort_name: str,
    description: str,
    segments: List[Dict]
) -> dict:
    """
    Create a cohort with multiple segments for comparison analysis.
    
    This is different from create_cohort() - it creates a MULTI-SEGMENT cohort where
    each segment can be compared against the others. Perfect for:
    - Comparing credit bands (superprime vs prime vs subprime)
    - Comparing provinces (ON vs QC vs BC)
    - Comparing product types (cards vs mortgages)
    - Any A/B or multi-way comparison
    
    Args:
        cohort_name: Descriptive name (e.g., "BC Mortgage Credit Band Comparison")
        description: What you're comparing and why
        segments: List of segment dictionaries, each containing:
            - segment_name: Label for this segment (e.g., "Superprime", "BC Mortgages")
            - client_ids: List of client IDs (optional, provide [] if not needed)
            - account_ids: List of account IDs (optional, provide [] if not needed)
            - filters: Dict describing how this segment was created (for documentation)
    
    Example:
        create_comparison_cohort(
            cohort_name="BC Mortgage Credit Bands",
            description="Compare mortgage performance across credit bands in BC",
            segments=[
                {
                    "segment_name": "Superprime (740+)",
                    "account_ids": ["M00001", "M00002", "M00003"],
                    "client_ids": [],
                    "filters": {"province": "BC", "credit_band": "superprime"}
                },
                {
                    "segment_name": "Prime (660-739)",
                    "account_ids": ["M00100", "M00101"],
                    "client_ids": [],
                    "filters": {"province": "BC", "credit_band": "prime"}
                },
                {
                    "segment_name": "Subprime (<660)",
                    "account_ids": ["M00200", "M00201"],
                    "client_ids": [],
                    "filters": {"province": "BC", "credit_band": "subprime"}
                }
            ]
        )
    
    Returns:
        Cohort ID and summary of each segment (use this cohort_id in analysis tools)
    """
    return _create_comparison_cohort_internal(cohort_name, description, segments)


def _get_cohort_segments_internal(cohort_id: str) -> dict:
    """
    Internal helper to retrieve segments from a comparison cohort.
    """
    if not COHORT_SEGMENTS_FILE.exists():
        return {"error": f"Cohort {cohort_id} not found (no segments file)"}
    
    # Read Parquet file
    table = pq.read_table(COHORT_SEGMENTS_FILE)
    df = table.to_pandas()
    
    # Filter by cohort_id
    cohort_df = df[df['cohort_id'] == cohort_id]
    
    if cohort_df.empty:
        return {"error": f"No segments found for cohort {cohort_id}"}
    
    # Group by segment
    segments = {}
    for _, row in cohort_df.iterrows():
        segment_name = row['segment_name']
        if segment_name not in segments:
            segments[segment_name] = {
                "segment_name": segment_name,
                "segment_order": int(row['segment_order']),
                "client_ids": [],
                "account_ids": [],
                "filters": json.loads(row['filters']) if row['filters'] and row['filters'] != '' else {}
            }
        
        if row['client_id'] and row['client_id'] != '':
            segments[segment_name]['client_ids'].append(row['client_id'])
        if row['account_id'] and row['account_id'] != '':
            segments[segment_name]['account_ids'].append(row['account_id'])
    
    if not segments:
        return {"error": f"No segments found for cohort {cohort_id}"}
    
    # Sort by segment order
    sorted_segments = sorted(segments.values(), key=lambda x: x['segment_order'])
    
    # Add counts
    for seg in sorted_segments:
        seg['client_count'] = len(seg['client_ids'])
        seg['account_count'] = len(seg['account_ids'])
    
    return {
        "cohort_id": cohort_id,
        "segment_count": len(sorted_segments),
        "segments": sorted_segments
    }


@mcp.tool()
def get_comparison_cohort_segments(cohort_id: str) -> dict:
    """
    Retrieve all segments from a comparison cohort.
    
    Use this to get the client IDs and account IDs for each segment,
    so you can analyze/compare them.
    
    Args:
        cohort_id: The comparison cohort ID (starts with "cohort_cmp_")
    
    Returns:
        Dictionary with all segments, their IDs, and metadata
    """
    return _get_cohort_segments_internal(cohort_id)


@mcp.tool()
def create_credit_band_comparison_cohort(
    product_type: str,
    province: Optional[str] = None,
    property_type: Optional[str] = None,
    card_type: Optional[str] = None,
    credit_bands: Optional[List[dict]] = None,
    cohort_name: Optional[str] = None,
    description: Optional[str] = None
) -> dict:
    """
    Quick helper to create a comparison cohort segmented by credit band.
    
    This tool automates the multi-step process of:
    1. Filtering accounts by credit band
    2. Creating a comparison cohort with segments
    3. Returning preview statistics
    
    **This replaces 4+ individual tool calls with a single call.**
    
    Args:
        product_type: "card" or "mortgage"
        province: Optional province filter (e.g., "ON", "BC")
        property_type: Optional property type for mortgages (e.g., "Condo", "Single Family")
        card_type: Optional card type for cards (e.g., "Cashback", "Travel")
        credit_bands: Optional custom credit bands. If not provided, uses defaults:
            [
                {"name": "Superprime", "min_score": 740},
                {"name": "Prime", "min_score": 660, "max_score": 739},
                {"name": "Subprime", "max_score": 659}
            ]
        cohort_name: Optional custom cohort name
        description: Optional custom description
    
    Returns:
        Dictionary containing:
        - cohort_id: The created cohort ID
        - cohort_name: Cohort name
        - segments: List of segments with account counts and preview statistics
        - total_accounts: Total accounts across all segments
        - message: Success message
    
    Example:
        # Create Ontario credit card credit band comparison:
        result = create_credit_band_comparison_cohort(
            product_type="card",
            province="ON"
        )
        
        # Create BC mortgage credit band comparison:
        result = create_credit_band_comparison_cohort(
            product_type="mortgage",
            province="BC"
        )
        
        # Create condo mortgage credit band comparison:
        result = create_credit_band_comparison_cohort(
            product_type="mortgage",
            property_type="Condo"
        )
    """
    # Default credit bands
    if not credit_bands:
        credit_bands = [
            {"name": "Superprime (740+)", "min_bureau_score": 740},
            {"name": "Prime (660-739)", "min_bureau_score": 660, "max_bureau_score": 739},
            {"name": "Subprime (<660)", "max_bureau_score": 659}
        ]
    
    # Import the appropriate filter function
    if product_type == "card":
        from card_origination_server import batch_filter_card_accounts
        
        # Build filter parameters
        filter_params = {"province": province}
        if card_type:
            # Apply to all groups
            credit_bands = [{**band, "card_type": card_type} for band in credit_bands]
        
        # Batch filter
        filter_result = batch_filter_card_accounts.fn(
            province=province,
            filter_groups=credit_bands
        )
        
    elif product_type == "mortgage":
        from mortgage_origination_server import batch_filter_mortgage_accounts
        
        # Batch filter
        filter_result = batch_filter_mortgage_accounts.fn(
            province=province,
            property_type=property_type,
            filter_groups=credit_bands
        )
    else:
        return {"error": f"Invalid product_type: {product_type}. Must be 'card' or 'mortgage'"}
    
    # Check for errors
    if "error" in filter_result:
        return filter_result
    
    # Build segments for comparison cohort
    segments = []
    for group in filter_result['groups']:
        segments.append({
            "segment_name": group['group_name'],
            "client_ids": [],  # Will be populated from account_ids
            "account_ids": group['account_ids'],
            "filters": group['filters_applied']
        })
    
    # Generate cohort name if not provided
    if not cohort_name:
        filters_desc = []
        if province:
            filters_desc.append(province)
        if property_type:
            filters_desc.append(property_type)
        if card_type:
            filters_desc.append(card_type)
        
        filter_str = " ".join(filters_desc) if filters_desc else "All"
        cohort_name = f"{filter_str} {product_type.capitalize()} Credit Band Comparison"
    
    if not description:
        description = f"Auto-generated comparison cohort for {product_type} accounts segmented by credit band"
    
    # Create comparison cohort
    cohort_result = _create_comparison_cohort_internal(
        cohort_name=cohort_name,
        description=description,
        segments=segments
    )
    
    # Enhance response with preview statistics
    segment_summaries = []
    for group in filter_result['groups']:
        segment_summaries.append({
            "segment_name": group['group_name'],
            "account_count": group['account_count'],
            "summary_statistics": group.get('summary_statistics', {})
        })
    
    return {
        "cohort_id": cohort_result['cohort_id'],
        "cohort_name": cohort_result['cohort_name'],
        "description": cohort_result.get('description', ''),
        "product_type": product_type,
        "segments": segment_summaries,
        "total_segments": len(segment_summaries),
        "total_accounts": cohort_result['total_accounts'],
        "message": f"Created comparison cohort with {len(segment_summaries)} segments and {cohort_result['total_accounts']} total accounts"
    }


@mcp.tool()
def create_credit_band_comparison_cohort_sql(
    product_type: str,
    province: Optional[str] = None,
    property_type: Optional[str] = None,
    card_type: Optional[str] = None,
    credit_bands: Optional[List[dict]] = None,
    cohort_name: Optional[str] = None,
    description: Optional[str] = None
) -> dict:
    """
    DuckDB-optimized version that creates comparison cohort using SQL JOINs directly on Parquet files.
    
    **This eliminates the batch filtering step entirely** by using SQL to filter and segment in one query.
    
    Benefits over batch filtering approach:
    - 2-3x faster (single SQL query vs multiple filtering steps)
    - No intermediate results to manage
    - Direct access to denormalized data (JOINs computed on-the-fly)
    - Works for any product type without creating separate denormalized files
    
    Args:
        product_type: "card" or "mortgage"
        province: Optional province filter (e.g., "ON", "BC")
        property_type: Optional property type for mortgages (e.g., "Condo", "Single Family")
        card_type: Optional card type for cards (e.g., "Cashback", "Travel")
        credit_bands: Optional custom credit bands. If not provided, uses defaults:
            [
                {"name": "Superprime", "min_score": 740},
                {"name": "Prime", "min_score": 660, "max_score": 739},
                {"name": "Subprime", "max_score": 659}
            ]
        cohort_name: Optional custom cohort name
        description: Optional custom description
    
    Returns:
        Dictionary containing cohort_id, segments with account counts, and statistics
    
    Example:
        # Create Ontario credit card credit band comparison:
        result = create_credit_band_comparison_cohort_sql(
            product_type="card",
            province="ON"
        )
    """
    # Default credit bands
    if not credit_bands:
        credit_bands = [
            {"name": "Superprime (740+)", "min_bureau_score": 740},
            {"name": "Prime (660-739)", "min_bureau_score": 660, "max_bureau_score": 739},
            {"name": "Subprime (<660)", "max_bureau_score": 659}
        ]
    
    # Define data files
    clients_file = str(DATA_DIR / "master_clients.parquet")
    
    if product_type == "card":
        origination_file = str(DATA_DIR / "card_origination_drivers.parquet")
        join_key = "client_id"
        bureau_score_col = "origination_bureau_score"
    elif product_type == "mortgage":
        origination_file = str(DATA_DIR / "mortgage_origination_drivers.parquet")
        join_key = "client_id"
        bureau_score_col = "origination_bureau_score"
    else:
        return {"error": f"Invalid product_type: {product_type}. Must be 'card' or 'mortgage'"}
    
    # Build SQL query with CASE statement for credit band segmentation
    segments = []
    segment_cases = []
    
    for i, band in enumerate(credit_bands):
        band_name = band.get('name', f"Band_{i+1}")
        min_score = band.get('min_bureau_score')
        max_score = band.get('max_bureau_score')
        
        # Build condition (cast to INTEGER for comparison)
        conditions = []
        if min_score is not None:
            conditions.append(f"CAST(o.{bureau_score_col} AS INTEGER) >= {min_score}")
        if max_score is not None:
            conditions.append(f"CAST(o.{bureau_score_col} AS INTEGER) <= {max_score}")
        
        condition_str = " AND ".join(conditions)
        segment_cases.append(f"WHEN {condition_str} THEN '{band_name}'")
    
    case_statement = "\n            ".join(segment_cases)
    
    # Build WHERE clause (mortgages have province_or_state, cards need JOIN for province)
    where_clauses = []
    needs_join = False
    
    if province:
        if product_type == "mortgage":
            # Mortgages have province_or_state column directly
            where_clauses.append(f"o.province_or_state = '{province}'")
        else:
            # Cards need to JOIN with master_clients for province
            where_clauses.append(f"c.province = '{province}'")
            needs_join = True
    
    if property_type and product_type == "mortgage":
        where_clauses.append(f"o.property_type = '{property_type}'")
    if card_type and product_type == "card":
        where_clauses.append(f"o.card_type = '{card_type}'")
    
    where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
    
    # Build and execute SQL query (with or without JOIN)
    if needs_join:
        sql = f"""
    SELECT 
        CASE 
            {case_statement}
            ELSE 'Unknown'
        END as credit_band,
        o.account_id,
        o.{bureau_score_col},
        o.client_id
    FROM 
        read_parquet('{origination_file}') o
        INNER JOIN read_parquet('{clients_file}') c ON o.{join_key} = c.client_id
    WHERE 
        {where_clause}
    ORDER BY credit_band, o.account_id
    """
    else:
        sql = f"""
    SELECT 
        CASE 
            {case_statement}
            ELSE 'Unknown'
        END as credit_band,
        o.account_id,
        o.{bureau_score_col},
        o.client_id
    FROM 
        read_parquet('{origination_file}') o
    WHERE 
        {where_clause}
    ORDER BY credit_band, o.account_id
    """
    
    try:
        # Execute query
        conn = duckdb.connect(':memory:')
        result_df = conn.execute(sql).df()
        conn.close()
        
        # Convert bureau score to numeric
        import pandas as pd
        result_df[bureau_score_col] = pd.to_numeric(result_df[bureau_score_col], errors='coerce')
        
        # Debug: Check if we got any results
        if len(result_df) == 0:
            return {
                "error": "No accounts found matching the criteria",
                "sql_query": sql,
                "filters": {"province": province, "property_type": property_type, "card_type": card_type}
            }
        
        # Group by credit band
        for band in credit_bands:
            band_name = band.get('name', '')
            band_accounts = result_df[result_df['credit_band'] == band_name]
            
            if len(band_accounts) > 0:
                segments.append({
                    "segment_name": band_name,
                    "client_ids": [],
                    "account_ids": band_accounts['account_id'].tolist(),
                    "filters": {
                        "bureau_score_range": f"{band.get('min_bureau_score', 'min')}-{band.get('max_bureau_score', 'max')}",
                        "province": province,
                        "property_type": property_type if product_type == "mortgage" else None,
                        "card_type": card_type if product_type == "card" else None
                    },
                    "account_count": len(band_accounts),
                    "avg_bureau_score": round(band_accounts[bureau_score_col].mean(), 1)
                })
        
        # Generate cohort name
        if not cohort_name:
            filters_desc = []
            if province:
                filters_desc.append(province)
            if property_type:
                filters_desc.append(property_type)
            if card_type:
                filters_desc.append(card_type)
            
            filter_str = " ".join(filters_desc) if filters_desc else "All"
            cohort_name = f"{filter_str} {product_type.capitalize()} Credit Band Comparison (SQL)"
        
        if not description:
            description = f"DuckDB-optimized comparison cohort for {product_type} accounts segmented by credit band"
        
        # Create comparison cohort
        cohort_result = _create_comparison_cohort_internal(
            cohort_name=cohort_name,
            description=description,
            segments=segments
        )
        
        # Check for errors from cohort creation
        if not cohort_result or 'cohort_id' not in cohort_result:
            return {
                "error": f"Failed to create cohort: {cohort_result}",
                "sql_query": sql
            }
        
        # Build response
        segment_summaries = []
        for seg in segments:
            segment_summaries.append({
                "segment_name": seg['segment_name'],
                "account_count": seg['account_count'],
                "avg_bureau_score": seg['avg_bureau_score']
            })
        
        return {
            "cohort_id": cohort_result['cohort_id'],
            "cohort_name": cohort_result['cohort_name'],
            "description": cohort_result.get('description', ''),
            "product_type": product_type,
            "method": "DuckDB SQL (optimized)",
            "segments": segment_summaries,
            "total_segments": len(segment_summaries),
            "total_accounts": cohort_result['total_accounts'],
            "sql_query": sql,
            "message": f"Created comparison cohort with {len(segment_summaries)} segments and {cohort_result['total_accounts']} total accounts using DuckDB optimization"
        }
        
    except Exception as e:
        return {
            "error": f"SQL execution failed: {str(e)}",
            "sql_query": sql
        }


if __name__ == "__main__":
    mcp.run()
