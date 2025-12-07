"""
Shared cohort resolution utilities for all MCP servers.
This module provides functions to resolve cohort_ids to client/account lists.
Supports both simple cohorts and comparison cohorts.
Uses Parquet files for better performance.
"""

import csv
import json
import pyarrow.parquet as pq
from pathlib import Path
from typing import List, Optional, Dict

# Data directory - relative to servers folder
DATA_DIR = Path(__file__).parent.parent / "data"
COHORTS_FILE = DATA_DIR / "cohorts.parquet"
COHORT_MEMBERS_FILE = DATA_DIR / "cohort_members.parquet"
COHORTS_V2_FILE = DATA_DIR / "cohorts_v2.parquet"
COHORT_SEGMENTS_FILE = DATA_DIR / "cohort_segments.parquet"


def resolve_cohort_to_clients(cohort_id: str) -> List[str]:
    """
    Resolves a cohort_id to a list of client_ids.
    
    Args:
        cohort_id: The cohort identifier
    
    Returns:
        List of client_ids in the cohort
    
    Raises:
        ValueError: If cohort not found
    """
    if not COHORT_MEMBERS_FILE.exists():
        raise ValueError(f"Cohort members file not found")
    
    # Read Parquet file
    table = pq.read_table(COHORT_MEMBERS_FILE)
    df = table.to_pandas()
    
    # Filter by cohort_id
    cohort_df = df[df['cohort_id'] == cohort_id]
    client_ids = cohort_df['client_id'].tolist()
    
    if not client_ids:
        raise ValueError(f"Cohort {cohort_id} not found or has no members")
    
    return client_ids


def resolve_cohort_to_accounts(cohort_id: str, account_file: Path, account_id_field: str = "account_id", client_id_field: str = "client_id") -> List[str]:
    """
    Resolves a cohort_id to a list of account_ids by joining with account data.
    
    Args:
        cohort_id: The cohort identifier
        account_file: Path to the account CSV file (e.g., card_origination_drivers.csv)
        account_id_field: Name of the account ID field in the CSV (default: "account_id")
        client_id_field: Name of the client ID field in the CSV (default: "client_id")
    
    Returns:
        List of account_ids for accounts belonging to clients in the cohort
    
    Raises:
        ValueError: If cohort not found
    """
    # First, get all client_ids in the cohort
    client_ids = resolve_cohort_to_clients(cohort_id)
    client_id_set = set(client_ids)
    
    # Now find all accounts for those clients
    if not account_file.exists():
        raise ValueError(f"Account file {account_file} not found")
    
    # Read Parquet file and filter by client IDs
    table = pq.read_table(account_file)
    df = table.to_pandas()
    
    # Filter by client_ids
    filtered_df = df[df[client_id_field].isin(client_id_set)]
    account_ids = filtered_df[account_id_field].tolist()
    
    return account_ids


def is_valid_cohort(cohort_id: str) -> bool:
    """
    Check if a cohort_id exists.
    
    Args:
        cohort_id: The cohort identifier
    
    Returns:
        True if cohort exists, False otherwise
    """
    if not COHORTS_FILE.exists():
        return False
    
    with open(COHORTS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['cohort_id'] == cohort_id:
                return True
    
    return False


def get_cohort_info(cohort_id: str) -> dict:
    """
    Get metadata about a cohort.
    
    Args:
        cohort_id: The cohort identifier
    
    Returns:
        Dictionary with cohort metadata
    
    Raises:
        ValueError: If cohort not found
    """
    if not COHORTS_FILE.exists():
        raise ValueError(f"Cohorts file not found")
    
    with open(COHORTS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['cohort_id'] == cohort_id:
                return {
                    "cohort_id": row['cohort_id'],
                    "cohort_name": row['cohort_name'],
                    "description": row['description'],
                    "created_date": row['created_date'],
                    "client_count": int(row['client_count'])
                }
    
    raise ValueError(f"Cohort {cohort_id} not found")


def resolve_filter(
    cohort_id: Optional[str] = None,
    client_ids: Optional[List[str]] = None,
    segment: Optional[str] = None,
    province_group: Optional[str] = None
) -> List[str]:
    """
    Smart filter resolution: accepts cohort_id OR explicit filters.
    Returns list of client_ids to use for filtering.
    
    Args:
        cohort_id: Optional cohort identifier
        client_ids: Optional explicit list of client IDs
        segment: Optional segment filter (used if no cohort_id)
        province_group: Optional province group filter (used if no cohort_id)
    
    Returns:
        List of client_ids to filter by, or None for no filtering
    """
    # Priority 1: cohort_id
    if cohort_id:
        return resolve_cohort_to_clients(cohort_id)
    
    # Priority 2: explicit client_ids
    if client_ids:
        return client_ids
    
    # Priority 3: return None to indicate "use other filters"
    return None


def is_comparison_cohort(cohort_id: str) -> bool:
    """
    Check if a cohort_id represents a comparison cohort.
    
    Args:
        cohort_id: The cohort identifier
    
    Returns:
        True if this is a comparison cohort, False otherwise
    """
    return cohort_id.startswith("cohort_cmp_")


def resolve_comparison_cohort_segments(cohort_id: str) -> Dict[str, Dict]:
    """
    Resolve a comparison cohort to its segments with client/account IDs.
    
    Args:
        cohort_id: The comparison cohort identifier (must start with "cohort_cmp_")
    
    Returns:
        Dictionary mapping segment_name to segment data:
        {
            "Superprime (740+)": {
                "segment_order": 0,
                "client_ids": ["C00101", "C00102"],
                "account_ids": ["M00001", "M00002"],
                "filters": {...}
            },
            "Prime (660-739)": {...},
            ...
        }
    
    Raises:
        ValueError: If cohort not found or not a comparison cohort
    """
    if not is_comparison_cohort(cohort_id):
        raise ValueError(f"Cohort {cohort_id} is not a comparison cohort (must start with 'cohort_cmp_')")
    
    if not COHORT_SEGMENTS_FILE.exists():
        raise ValueError(f"Cohort segments file not found")
    
    # Read Parquet file
    table = pq.read_table(COHORT_SEGMENTS_FILE)
    df = table.to_pandas()
    
    # Filter by cohort_id
    cohort_df = df[df['cohort_id'] == cohort_id]
    
    if cohort_df.empty:
        raise ValueError(f"Comparison cohort {cohort_id} not found or has no segments")
    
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
    
    return segments


def resolve_comparison_cohort_to_account_segments(cohort_id: str) -> Dict[str, List[str]]:
    """
    Resolve a comparison cohort to a simple mapping of segment_name -> account_ids.
    Useful for analysis tools that need to process each segment separately.
    
    Args:
        cohort_id: The comparison cohort identifier
    
    Returns:
        Dictionary mapping segment names to lists of account IDs:
        {
            "Superprime (740+)": ["M00001", "M00002", "M00003"],
            "Prime (660-739)": ["M00100", "M00101"],
            "Subprime (<660)": ["M00200", "M00201"]
        }
    """
    segments = resolve_comparison_cohort_segments(cohort_id)
    return {
        name: data['account_ids']
        for name, data in sorted(segments.items(), key=lambda x: x[1]['segment_order'])
    }


def resolve_comparison_cohort_to_client_segments(cohort_id: str) -> Dict[str, List[str]]:
    """
    Resolve a comparison cohort to a simple mapping of segment_name -> client_ids.
    
    Args:
        cohort_id: The comparison cohort identifier
    
    Returns:
        Dictionary mapping segment names to lists of client IDs
    """
    segments = resolve_comparison_cohort_segments(cohort_id)
    return {
        name: data['client_ids']
        for name, data in sorted(segments.items(), key=lambda x: x[1]['segment_order'])
    }
