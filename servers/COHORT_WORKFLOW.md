# Cohort-Based Agentic Workflow Architecture

## Problem: Passing Large Lists is Inefficient

### ❌ Old Approach (Don't do this):
```python
# Step 1: Get cohort members (could be thousands)
members = get_cohort_members("cohort_001", limit=5000)
# Returns: {"members": ["C00001", "C00002", ..., "C05000"]}

# Step 2: Pass huge list to another server
performance = get_card_performance_summary(
    client_ids=members['members']  # Passing 5000 IDs!
)

# Problems:
# - Large JSON payloads between tool calls
# - Network overhead
# - Memory inefficient
# - Hard to read/debug
```

## ✅ New Approach: Reference by Cohort ID

### Architecture:
1. **Cohort Definition Server** (client_cohort_server.py)
   - Creates and stores cohorts
   - Assigns unique cohort_id
   - Stores membership in shared CSV files

2. **Shared Cohort Resolution** (cohort_utils.py)
   - All servers import this utility
   - Provides `resolve_cohort_to_clients()` and `resolve_cohort_to_accounts()`
   - Servers resolve cohort_id internally

3. **Analysis Servers** (card_performance, mortgage, etc.)
   - Accept `cohort_id` parameter
   - Resolve internally using cohort_utils
   - No need to pass client/account lists

### How It Works:

```python
# Step 1: Agent creates cohort (ONE TIME)
cohort = create_cohort(
    cohort_name="High Risk Ontario Mass",
    segment="Mass",
    province_group="Ontario"
)
# Returns: {"cohort_id": "cohort_20241206_001", "member_count": 2341}

# Step 2: Agent uses cohort_id across multiple servers
# No lists passed - just the ID!

# Card performance analysis
card_perf = get_card_performance_summary(
    snapshot_date="2024-11-01",
    cohort_id="cohort_20241206_001"  # Just pass the ID!
)

# Risk analysis
risk_summary = get_cohort_risk_summary(
    cohort_id="cohort_20241206_001"  # Same ID!
)

# Mortgage analysis
mortgage_perf = get_mortgage_performance_summary(
    snapshot_date="2024-11-01",
    cohort_id="cohort_20241206_001"  # Same ID again!
)

# Step 3: Compare results
# Agent now has performance metrics from multiple products
# All for the same cohort, referenced by ID
```

## Benefits:

### 1. **Efficiency**
- ✅ Small payloads (just cohort_id string)
- ✅ No large list serialization/deserialization
- ✅ Faster tool execution

### 2. **Clarity**
- ✅ Easy to read agent workflows
- ✅ Clear intent (analyzing "cohort_20241206_001")
- ✅ Better debugging and logging

### 3. **Consistency**
- ✅ Same cohort definition used everywhere
- ✅ No risk of list getting corrupted in transit
- ✅ Reproducible analysis

### 4. **Scalability**
- ✅ Works with cohorts of any size (10 or 10,000 members)
- ✅ No memory issues from large lists
- ✅ Database-like reference pattern

## Implementation Pattern for All Servers:

```python
# In each server file:

from cohort_utils import resolve_cohort_to_accounts, is_valid_cohort

@mcp.tool()
def analyze_something(cohort_id: Optional[str] = None, other_params...):
    """Tool that can filter by cohort."""
    
    # Resolve cohort to account IDs if provided
    target_account_ids = None
    if cohort_id:
        try:
            target_account_ids = set(resolve_cohort_to_accounts(
                cohort_id, 
                ACCOUNT_FILE,
                account_id_field="account_id",
                client_id_field="client_id"
            ))
        except ValueError as e:
            return {"error": str(e)}
    
    # Load data
    all_data = load_data()
    
    # Filter by cohort if specified
    if target_account_ids:
        data = [row for row in all_data if row['account_id'] in target_account_ids]
    else:
        data = all_data
    
    # Perform analysis...
    return results
```

## Example: Complete Agent Workflow

**User Question:** "Compare delinquency rates between Mass segment in BC vs Ontario for November 2024"

**Agent Execution:**
```python
# 1. Create cohorts (minimal data passed)
bc_cohort = create_cohort(
    cohort_name="Mass BC",
    segment="Mass",
    province_group="BC"
)
# Returns: cohort_id="cohort_20241206_100001"

on_cohort = create_cohort(
    cohort_name="Mass Ontario", 
    segment="Mass",
    province_group="Ontario"
)
# Returns: cohort_id="cohort_20241206_100002"

# 2. Get performance metrics (just pass IDs)
bc_perf = get_card_performance_summary(
    snapshot_date="2024-11-01",
    cohort_id="cohort_20241206_100001"
)
# Returns: {
#   "cohort_id": "cohort_20241206_100001",
#   "account_count": 1891,
#   "dpd_30_plus_rate": 5.9,
#   ...
# }

on_perf = get_card_performance_summary(
    snapshot_date="2024-11-01",
    cohort_id="cohort_20241206_100002"
)
# Returns: {
#   "cohort_id": "cohort_20241206_100002",
#   "account_count": 3245,
#   "dpd_30_plus_rate": 4.1,
#   ...
# }

# 3. Agent compares and reports:
# "BC Mass segment has 5.9% DPD 30+ rate vs Ontario at 4.1%"
# "BC cohort is smaller (1,891 accounts) but shows higher delinquency"

# 4. Cleanup (optional)
delete_cohort("cohort_20241206_100001")
delete_cohort("cohort_20241206_100002")
```

## Data Flow Diagram:

```
┌─────────────────────┐
│   Agent Request     │
│ "Analyze BC vs ON"  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────────┐
│  Client Cohort Server           │
│  create_cohort()                │
│  - Applies filters              │
│  - Stores in cohorts.csv        │
│  - Stores members in            │
│    cohort_members.csv           │
│  Returns: cohort_id             │
└──────────┬──────────────────────┘
           │
           │ cohort_id="cohort_001"
           │
           ▼
┌─────────────────────────────────┐
│  Card Performance Server        │
│  get_performance_summary(       │
│    cohort_id="cohort_001"       │
│  )                              │
│  - Imports cohort_utils         │
│  - Calls resolve_cohort_to_     │
│    accounts()                   │
│  - Reads cohort_members.csv     │
│  - Joins with card_origination  │
│  - Filters performance data     │
│  - Returns metrics              │
└─────────────────────────────────┘
```

## Key Files:

1. **cohort_utils.py** - Shared utility (all servers import this)
2. **data/cohorts.csv** - Cohort definitions
3. **data/cohort_members.csv** - Client membership
4. **Each server** - Imports cohort_utils and accepts cohort_id

## Status:

✅ cohort_utils.py created
✅ client_cohort_server.py updated with creation tools
✅ card_performance_server.py updated to accept cohort_id
⏳ TODO: Update remaining servers (card_origination, mortgage_origination, mortgage_performance, client_risk)

This architecture enables efficient, scalable, and clear agentic workflows!
