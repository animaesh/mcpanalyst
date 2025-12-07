"""
Enhanced Cohort System - Supporting Comparison Analysis

New cohort structure supports:
1. Multi-segment cohorts (e.g., superprime vs prime vs subprime)
2. Both client IDs and account IDs
3. Segment tags for each group within the cohort
4. Comparison-ready data structure
"""

import csv
import json
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent / "data"
COHORTS_FILE = DATA_DIR / "cohorts_v2.csv"
COHORT_SEGMENTS_FILE = DATA_DIR / "cohort_segments.csv"


def create_comparison_cohort(
    cohort_name: str,
    description: str,
    segments: List[Dict]
) -> dict:
    """
    Create a cohort designed for comparison analysis.
    
    Args:
        cohort_name: Name for the cohort
        description: Description of what's being compared
        segments: List of segment definitions, each containing:
            - segment_name: Name of this segment (e.g., "Superprime", "BC Mortgages")
            - client_ids: List of client IDs in this segment (optional)
            - account_ids: List of account IDs in this segment (optional)
            - filters: Dict of filters used to create this segment
            
    Example:
        create_comparison_cohort(
            cohort_name="BC Mortgage Credit Band Comparison",
            description="Compare mortgage holders in BC across credit bands",
            segments=[
                {
                    "segment_name": "Superprime",
                    "account_ids": ["M00001", "M00002"],
                    "filters": {"province": "BC", "credit_band": "superprime"}
                },
                {
                    "segment_name": "Prime", 
                    "account_ids": ["M00100", "M00101"],
                    "filters": {"province": "BC", "credit_band": "prime"}
                },
                {
                    "segment_name": "Subprime",
                    "account_ids": ["M00200", "M00201"],
                    "filters": {"province": "BC", "credit_band": "subprime"}
                }
            ]
        )
    
    Returns:
        Cohort ID and summary of each segment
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
    
    # Save cohort metadata
    COHORTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # Create header if file doesn't exist
    if not COHORTS_FILE.exists():
        with open(COHORTS_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'cohort_id', 'cohort_name', 'description', 'created_date',
                'cohort_type', 'segment_count', 'total_clients', 'total_accounts'
            ])
    
    with open(COHORTS_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            cohort_id,
            cohort_name,
            description,
            datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'comparison',
            len(segments),
            total_clients,
            total_accounts
        ])
    
    # Save segment details
    if not COHORT_SEGMENTS_FILE.exists():
        with open(COHORT_SEGMENTS_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'cohort_id', 'segment_name', 'segment_order', 
                'client_id', 'account_id', 'filters'
            ])
    
    with open(COHORT_SEGMENTS_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        for seg_idx, segment in enumerate(segments):
            segment_name = segment['segment_name']
            filters_json = json.dumps(segment.get('filters', {}))
            
            # Write client IDs
            for client_id in segment.get('client_ids', []):
                writer.writerow([
                    cohort_id,
                    segment_name,
                    seg_idx,
                    client_id,
                    '',  # no account_id
                    filters_json
                ])
            
            # Write account IDs
            for account_id in segment.get('account_ids', []):
                writer.writerow([
                    cohort_id,
                    segment_name,
                    seg_idx,
                    '',  # no client_id
                    account_id,
                    filters_json
                ])
    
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
        "message": f"Comparison cohort '{cohort_name}' created with {len(segments)} segments"
    }


def get_cohort_segments(cohort_id: str) -> dict:
    """
    Retrieve all segments within a comparison cohort.
    
    Returns:
        Dictionary with segment data organized for comparison
    """
    if not COHORT_SEGMENTS_FILE.exists():
        return {"error": f"Cohort {cohort_id} not found"}
    
    segments = {}
    
    with open(COHORT_SEGMENTS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['cohort_id'] != cohort_id:
                continue
            
            segment_name = row['segment_name']
            if segment_name not in segments:
                segments[segment_name] = {
                    "segment_name": segment_name,
                    "segment_order": int(row['segment_order']),
                    "client_ids": [],
                    "account_ids": [],
                    "filters": json.loads(row['filters']) if row['filters'] else {}
                }
            
            if row['client_id']:
                segments[segment_name]['client_ids'].append(row['client_id'])
            if row['account_id']:
                segments[segment_name]['account_ids'].append(row['account_id'])
    
    if not segments:
        return {"error": f"No segments found for cohort {cohort_id}"}
    
    # Sort by segment order
    sorted_segments = sorted(segments.values(), key=lambda x: x['segment_order'])
    
    return {
        "cohort_id": cohort_id,
        "segment_count": len(sorted_segments),
        "segments": sorted_segments
    }


if __name__ == "__main__":
    # Example: Create a comparison cohort
    result = create_comparison_cohort(
        cohort_name="BC Mortgage Credit Band Comparison",
        description="Compare BC mortgage holders across credit bands",
        segments=[
            {
                "segment_name": "Superprime (740+)",
                "account_ids": ["M00001", "M00002", "M00003"],
                "filters": {"province": "BC", "credit_band": "superprime", "min_score": 740}
            },
            {
                "segment_name": "Prime (660-739)",
                "account_ids": ["M00100", "M00101", "M00102"],
                "filters": {"province": "BC", "credit_band": "prime", "min_score": 660, "max_score": 739}
            },
            {
                "segment_name": "Subprime (<660)",
                "account_ids": ["M00200", "M00201"],
                "filters": {"province": "BC", "credit_band": "subprime", "max_score": 659}
            }
        ]
    )
    
    print(json.dumps(result, indent=2))
    
    if "cohort_id" in result:
        print("\nRetrieving segments...")
        segments = get_cohort_segments(result['cohort_id'])
        print(json.dumps(segments, indent=2))
