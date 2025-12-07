# Prompt: Implement DuckDB SQL Optimization for MCP Analytics

## Context
I have an MCP (Model Context Protocol) analytics system with multiple product servers (cards, mortgages, etc.) that use normalized Parquet files. Currently, creating cohorts requires multiple batch filtering steps with JOINs across tables, which is slow and requires maintaining separate functions for each product.

## Problem
The current workflow for creating credit band comparison cohorts requires:
1. Batch filtering accounts by credit bands (3 calls)
2. Creating cohort with segments (1 call)
3. Getting profiles (2+ calls)
Total: 6+ tool calls, ~2.5 seconds for 4,000 accounts

## Goal
Implement DuckDB-based SQL queries that:
- Perform filtering and JOINs directly on Parquet files in a single query
- Eliminate the need for denormalized datasets
- Achieve 20-30x performance improvement
- Work for all product types (cards, mortgages, loans, etc.)
- Maintain normalized storage with denormalized query performance

## Requirements

### 1. Add DuckDB Dependency
```python
import duckdb
```

### 2. Create SQL-based Cohort Creation Function
Function signature:
```python
def create_credit_band_comparison_cohort_sql(
    product_type: str,  # "card" or "mortgage"
    province: Optional[str] = None,
    property_type: Optional[str] = None,  # mortgages only
    card_type: Optional[str] = None,  # cards only
    credit_bands: Optional[List[dict]] = None,
    cohort_name: Optional[str] = None,
    description: Optional[str] = None
) -> dict:
```

### 3. SQL Query Requirements
- Use `read_parquet()` to query Parquet files directly
- Use CASE statements for credit band segmentation:
  - Superprime: bureau_score >= 740
  - Prime: bureau_score 660-739
  - Subprime: bureau_score < 660
- Handle data type casting (bureau scores may be VARCHAR)
- Smart JOIN logic:
  - **Cards**: JOIN with master_clients for province filtering
  - **Mortgages**: Use province_or_state column directly (no JOIN needed)

### 4. Key Implementation Details

**File paths:**
```python
clients_file = "data/master_clients.parquet"
card_origination = "data/card_origination_drivers.parquet"
mortgage_origination = "data/mortgage_origination_drivers.parquet"
```

**Column names:**
- Bureau score: `origination_bureau_score` (needs CAST to INTEGER)
- Cards JOIN: `o.client_id = c.client_id` where c.province matches
- Mortgages: Use `o.province_or_state` directly (no JOIN)

**Example SQL (Cards with JOIN):**
```sql
SELECT 
    CASE 
        WHEN CAST(o.origination_bureau_score AS INTEGER) >= 740 THEN 'Superprime (740+)'
        WHEN CAST(o.origination_bureau_score AS INTEGER) >= 660 THEN 'Prime (660-739)'
        ELSE 'Subprime (<660)'
    END as credit_band,
    o.account_id,
    o.origination_bureau_score,
    o.client_id
FROM 
    read_parquet('data/card_origination_drivers.parquet') o
    INNER JOIN read_parquet('data/master_clients.parquet') c 
        ON o.client_id = c.client_id
WHERE 
    c.province = 'ON'
ORDER BY credit_band, o.account_id
```

**Example SQL (Mortgages without JOIN):**
```sql
SELECT 
    CASE 
        WHEN CAST(o.origination_bureau_score AS INTEGER) >= 740 THEN 'Superprime (740+)'
        WHEN CAST(o.origination_bureau_score AS INTEGER) >= 660 THEN 'Prime (660-739)'
        ELSE 'Subprime (<660)'
    END as credit_band,
    o.account_id,
    o.origination_bureau_score,
    o.client_id
FROM 
    read_parquet('data/mortgage_origination_drivers.parquet') o
WHERE 
    o.province_or_state = 'BC'
ORDER BY credit_band, o.account_id
```

### 5. Post-Processing
After executing SQL:
1. Convert bureau_score column to numeric: `pd.to_numeric(df[bureau_score_col], errors='coerce')`
2. Group results by credit_band
3. Build segments list with account_ids and statistics
4. Call existing `_create_comparison_cohort_internal()` to persist cohort
5. Return cohort_id, segments, and summary statistics

### 6. Error Handling
- Check if query returns 0 rows
- Validate cohort creation succeeded
- Return descriptive errors with SQL query for debugging

### 7. Return Format
```python
{
    "cohort_id": "cohort_cmp_20241207_123456",
    "cohort_name": "ON Card Credit Band Comparison (SQL)",
    "description": "DuckDB-optimized comparison cohort...",
    "product_type": "card",
    "method": "DuckDB SQL (optimized)",
    "segments": [
        {
            "segment_name": "Superprime (740+)",
            "account_count": 1505,
            "avg_bureau_score": 765.2
        },
        # ... more segments
    ],
    "total_segments": 3,
    "total_accounts": 4000,
    "sql_query": "SELECT ...",  # for debugging
    "message": "Created comparison cohort with 3 segments..."
}
```

## Expected Performance
- **Large datasets (4,000+ accounts)**: 20-30x faster (2.5s → 0.1s)
- **Small datasets (300 accounts)**: Similar or slightly faster
- **Memory**: No increase (streams from Parquet)
- **Storage**: No overhead (no denormalized files needed)

## Testing
Create test that compares:
1. Old batch filtering approach (baseline)
2. New DuckDB SQL approach (optimized)
3. Validate account counts match
4. Measure and report speedup

Test cases:
- Ontario credit cards (4,000 accounts)
- BC mortgages (327 accounts)
- Full 3-step workflow (cohort → profiles → insights)

## Success Criteria
✅ Single function replaces 4-step batch filtering process
✅ 20-30x performance improvement on large datasets
✅ Works for both cards and mortgages
✅ No denormalized datasets required
✅ Maintains normalized storage architecture
✅ All tests pass with matching account counts

## Files to Modify
- `client_cohort_server.py` - Add new SQL-based function
- `test_duckdb_optimization.py` - New test file with benchmarks

## Additional Context
The system uses FastMCP framework, Parquet for storage, and has existing cohort creation infrastructure (`_create_comparison_cohort_internal`) that handles persistence. The new function should integrate with this existing infrastructure while using DuckDB for the filtering/aggregation layer.
