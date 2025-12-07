# Comparison Cohorts for Multi-Segment Analysis

## Overview

**Comparison cohorts** are a new type of cohort designed specifically for comparing multiple segments side-by-side. Unlike simple cohorts (which group similar clients together), comparison cohorts contain **multiple labeled segments** that you want to analyze against each other.

## Key Concepts

### Simple Cohort vs Comparison Cohort

| Feature | Simple Cohort | Comparison Cohort |
|---------|--------------|-------------------|
| **Purpose** | Group similar clients | Compare different groups |
| **Structure** | Single list of client IDs | Multiple segments with labels |
| **Segments** | One (implicit) | Multiple (explicit) |
| **IDs Stored** | Client IDs only | Client IDs AND/OR Account IDs |
| **Use Case** | "Analyze Affluent clients" | "Compare superprime vs prime vs subprime" |
| **Cohort ID** | `cohort_YYYYMMDD_HHMMSS` | `cohort_cmp_YYYYMMDD_HHMMSS` |

### When to Use Comparison Cohorts

Use comparison cohorts when you want to:

✅ **Compare credit bands** - superprime vs prime vs subprime  
✅ **Compare geographies** - ON vs QC vs BC  
✅ **Compare product types** - cards vs mortgages vs LOCs  
✅ **Compare time periods** - Q1 originations vs Q2 vs Q3  
✅ **Compare customer segments** - Mass vs Affluent vs Premium  
✅ **A/B testing** - Control group vs treatment group  
✅ **Any multi-way comparison** - Any scenario with 2+ groups to compare

## Data Structure

### Comparison Cohort Files

**`cohorts_v2.csv`** - Cohort metadata
```csv
cohort_id,cohort_name,description,created_date,cohort_type,segment_count,total_clients,total_accounts
cohort_cmp_20251206_210731,BC Mortgage Credit Bands,Compare across credit bands,2025-12-06T21:07:31Z,comparison,3,12,12
```

**`cohort_segments.csv`** - Segment details (one row per client/account)
```csv
cohort_id,segment_name,segment_order,client_id,account_id,filters
cohort_cmp_20251206_210731,Superprime (740+),0,C00101,,"{""province"":""BC"",""credit_band"":""superprime""}"
cohort_cmp_20251206_210731,Superprime (740+),0,,M00001,"{""province"":""BC"",""credit_band"":""superprime""}"
cohort_cmp_20251206_210731,Prime (660-739),1,C00201,,"{""province"":""BC"",""credit_band"":""prime""}"
cohort_cmp_20251206_210731,Prime (660-739),1,,M00100,"{""province"":""BC"",""credit_band"":""prime""}"
```

### Segment Structure

Each segment contains:
- **`segment_name`**: Label for this group (e.g., "Superprime (740+)")
- **`segment_order`**: Order for display (0, 1, 2, ...)
- **`client_ids`**: List of client IDs in this segment
- **`account_ids`**: List of account IDs in this segment
- **`filters`**: Dict describing how this segment was created (for documentation)

## Creating Comparison Cohorts

### Step 1: Identify What to Compare

Example: "I want to compare BC mortgage holders across credit bands"

**Segments to create:**
1. Superprime (bureau score 740+)
2. Prime (bureau score 660-739)
3. Subprime (bureau score <660)

### Step 2: Filter Data to Get IDs

You would use other tools (mortgage origination server, client server) to filter and get the relevant IDs:

```python
# Pseudocode - actual filtering would use other MCP tools
superprime_accounts = filter_mortgages(province="BC", min_bureau_score=740)
prime_accounts = filter_mortgages(province="BC", min_bureau_score=660, max_bureau_score=739)
subprime_accounts = filter_mortgages(province="BC", max_bureau_score=659)
```

### Step 3: Call `create_comparison_cohort()`

```python
create_comparison_cohort(
    cohort_name="BC Mortgage Credit Band Comparison",
    description="Compare mortgage performance across credit bands in BC",
    segments=[
        {
            "segment_name": "Superprime (740+)",
            "account_ids": superprime_accounts,  # ["M00001", "M00002", ...]
            "client_ids": [],  # Optional - can provide both or just one
            "filters": {
                "province": "BC",
                "product": "mortgage",
                "credit_band": "superprime",
                "min_bureau_score": 740
            }
        },
        {
            "segment_name": "Prime (660-739)",
            "account_ids": prime_accounts,
            "client_ids": [],
            "filters": {
                "province": "BC",
                "product": "mortgage",
                "credit_band": "prime",
                "min_bureau_score": 660,
                "max_bureau_score": 739
            }
        },
        {
            "segment_name": "Subprime (<660)",
            "account_ids": subprime_accounts,
            "client_ids": [],
            "filters": {
                "province": "BC",
                "product": "mortgage",
                "credit_band": "subprime",
                "max_bureau_score": 659
            }
        }
    ]
)
```

**Returns:**
```json
{
  "cohort_id": "cohort_cmp_20251206_210731",
  "cohort_name": "BC Mortgage Credit Band Comparison",
  "cohort_type": "comparison",
  "segment_count": 3,
  "total_clients": 0,
  "total_accounts": 12,
  "segments": [
    {
      "segment_name": "Superprime (740+)",
      "segment_order": 0,
      "client_count": 0,
      "account_count": 5,
      "filters": {...}
    },
    ...
  ]
}
```

## Using Comparison Cohorts in Analysis

### Retrieve Segments

```python
get_comparison_cohort_segments("cohort_cmp_20251206_210731")
```

**Returns:**
```json
{
  "cohort_id": "cohort_cmp_20251206_210731",
  "segment_count": 3,
  "segments": [
    {
      "segment_name": "Superprime (740+)",
      "segment_order": 0,
      "client_ids": [],
      "account_ids": ["M00001", "M00002", "M00003", "M00010", "M00015"],
      "client_count": 0,
      "account_count": 5,
      "filters": {...}
    },
    ...
  ]
}
```

### Use in Analysis Tools

Analysis tools can now accept comparison cohort IDs and automatically:
1. Detect it's a comparison cohort (ID starts with `cohort_cmp_`)
2. Retrieve all segments
3. Analyze each segment separately
4. Return results organized by segment for comparison

Example workflow:
```
User: "Compare the average mortgage balance across credit bands in my BC comparison cohort"

Tool: get_comparison_cohort_segments(cohort_id)
Tool: For each segment, calculate average balance
Tool: Return comparison results

Response:
- Superprime (740+): $450,000 avg balance (5 accounts)
- Prime (660-739): $380,000 avg balance (4 accounts)  
- Subprime (<660): $320,000 avg balance (3 accounts)
```

## Utility Functions

### In `cohort_utils.py`

```python
# Check if a cohort is a comparison cohort
is_comparison_cohort("cohort_cmp_20251206_210731")  # True
is_comparison_cohort("cohort_20251206_185034")       # False

# Get full segment data
resolve_comparison_cohort_segments(cohort_id)
# Returns: {segment_name: {segment_order, client_ids, account_ids, filters}}

# Get just account IDs by segment (simplified)
resolve_comparison_cohort_to_account_segments(cohort_id)
# Returns: {"Superprime (740+)": ["M00001", ...], "Prime (660-739)": [...]}

# Get just client IDs by segment (simplified)
resolve_comparison_cohort_to_client_segments(cohort_id)
# Returns: {"Superprime (740+)": ["C00101", ...], "Prime (660-739)": [...]}
```

## Example Scenarios

### Scenario 1: Credit Band Comparison

**Goal**: Compare delinquency rates across credit bands for BC mortgages

**Steps**:
1. Filter mortgages by province=BC, segment into superprime/prime/subprime
2. Create comparison cohort with the 3 segments
3. Use cohort_id in performance analysis tool
4. Tool returns: "Superprime: 2% DQ, Prime: 8% DQ, Subprime: 15% DQ"

### Scenario 2: Geographic Comparison

**Goal**: Compare card utilization across provinces

**Steps**:
1. Filter card accounts by province (ON, QC, BC)
2. Create comparison cohort with 3 provincial segments
3. Use cohort_id in card performance tool
4. Tool returns utilization stats by province

### Scenario 3: Segment + Geography Matrix

**Goal**: Compare Mass vs Affluent segments within Ontario only

**Steps**:
1. Filter clients: province=ON AND segment=Mass → get client IDs
2. Filter clients: province=ON AND segment=Affluent → get client IDs  
3. Create comparison cohort with 2 segments
4. Use cohort_id in client risk tool
5. Tool returns risk metrics for each segment

## Best Practices

### Naming Conventions

✅ **Good segment names:**
- "Superprime (740+)"
- "Ontario Mortgages"
- "Q1 2024 Originations"
- "Mass Segment - BC"

❌ **Poor segment names:**
- "Group 1" (not descriptive)
- "segment_a" (unclear)
- "740" (missing context)

### Cohort Descriptions

Include:
- What you're comparing
- Why you're comparing it
- Key filters applied
- Time period if relevant

Example: "Compare mortgage performance across superprime, prime, and subprime credit bands in BC for originations in 2024"

### Segment Count

- **2 segments**: Simple A/B comparison
- **3-5 segments**: Multi-way comparison (most common)
- **6+ segments**: Consider if all segments are necessary

### Client vs Account IDs

- **Client IDs**: Use when analyzing client-level attributes (age, segment, tenure)
- **Account IDs**: Use when analyzing product-level attributes (balance, utilization, DPD)
- **Both**: Provide both when you need cross-level analysis

## Troubleshooting

**Q: Can I mix simple and comparison cohorts?**  
A: Yes! They're stored separately and work independently.

**Q: Can I have overlapping segments?**  
A: Yes, segments can share the same client/account IDs if needed for your analysis.

**Q: Can I update a comparison cohort after creation?**  
A: No, cohorts are immutable. Create a new one if you need different segments.

**Q: What if I want to compare more than 10 segments?**  
A: Technically possible but consider breaking into multiple cohorts for clarity.

**Q: Can segments have different filters?**  
A: Yes! Each segment has its own filter criteria - that's the whole point of comparison.

## Integration with Existing Tools

Analysis tools should check if a cohort_id is a comparison cohort:

```python
from cohort_utils import is_comparison_cohort, resolve_comparison_cohort_to_account_segments

def analyze_portfolio(cohort_id: str):
    if is_comparison_cohort(cohort_id):
        # Handle comparison cohort - analyze each segment
        segments = resolve_comparison_cohort_to_account_segments(cohort_id)
        results = {}
        for segment_name, account_ids in segments.items():
            results[segment_name] = calculate_metrics(account_ids)
        return {"comparison_results": results}
    else:
        # Handle simple cohort - analyze as one group
        account_ids = resolve_cohort_to_accounts(cohort_id, ...)
        return {"results": calculate_metrics(account_ids)}
```

This allows tools to work with both cohort types seamlessly!
