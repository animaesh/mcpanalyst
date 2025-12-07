# Prompt: BC Mortgage Credit Band Analysis

## Goal
Analyze BC mortgage performance across three credit bands (superprime, prime, subprime) by creating a comparison cohort and comparing key metrics.

## Step-by-Step Instructions

### Step 1: Filter BC Mortgage Accounts by Credit Band
Use `filter_mortgage_accounts` three times to get account IDs for each credit band:

**Superprime Segment:**
```
filter_mortgage_accounts(
    province="BC",
    min_bureau_score=740
)
```
Save the returned account_ids as `superprime_accounts`

**Prime Segment:**
```
filter_mortgage_accounts(
    province="BC",
    min_bureau_score=660,
    max_bureau_score=739
)
```
Save the returned account_ids as `prime_accounts`

**Subprime Segment:**
```
filter_mortgage_accounts(
    province="BC",
    max_bureau_score=659
)
```
Save the returned account_ids as `subprime_accounts`

### Step 2: Create Comparison Cohort
Use `create_comparison_cohort` to group these three segments:

```
create_comparison_cohort(
    cohort_name="BC Mortgage Credit Band Comparison",
    description="Compare BC mortgage performance across superprime, prime, and subprime",
    segments=[
        {
            "segment_name": "Superprime (740+)",
            "account_ids": [list from step 1],
            "client_ids": [],
            "filters": {
                "province": "BC",
                "product": "mortgage",
                "credit_band": "superprime",
                "min_bureau_score": 740
            }
        },
        {
            "segment_name": "Prime (660-739)",
            "account_ids": [list from step 1],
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
            "account_ids": [list from step 1],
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
Save the returned `cohort_id`

### Step 3: Retrieve Segment Details
Use `get_comparison_cohort_segments` to get the full segment data:

```
get_comparison_cohort_segments(cohort_id=[from step 2])
```

This returns all account IDs organized by segment.

### Step 4: Analyze Origination Characteristics by Segment
Use the bulk profiling tool to get origination metrics for all segments at once:

```
get_mortgage_origination_profile_by_cohort_segments(
    cohort_id=[from step 2]
)
```

This returns for each segment:
- Account count
- Property type distribution (Single Family, Condo, etc.)
- Occupancy distribution (Owner Occupied, Investment, etc.)
- Loan purpose distribution (Purchase, Refinance, etc.)
- Bureau score statistics (avg, min, max, median)
- DTI statistics (avg, min, max, median)
- Loan amount statistics (avg, min, max, median)
- LTV statistics (avg, min, max, median)
- First-time buyer percentage
- Newcomer percentage

### Step 5: Analyze Performance Metrics by Segment
Use the bulk profiling tool to get performance metrics for all segments:

```
get_mortgage_performance_profile_by_cohort_segments(
    cohort_id=[from step 2],
    snapshot_date="2024-11-26"
)
```
Note: Use snapshot_date="2024-11-26" (latest available date in the dataset)

This returns for each segment:
- Current balance statistics (total, avg, min, max, median)
- Payment statistics (scheduled vs actual)
- Delinquency rates (30+, 60+, 90+ DPD)
- Charge-off rate
- Prepayment statistics

### Step 6: Present Comparison Table
Show results in this format:

**Origination Characteristics:**
| Metric | Superprime (740+) | Prime (660-739) | Subprime (<660) |
|--------|-------------------|-----------------|-----------------|
| Account Count | [count] | [count] | [count] |
| Avg Bureau Score | [score] | [score] | [score] |
| Avg DTI | [ratio] | [ratio] | [ratio] |
| Avg Loan Amount | $[amount] | $[amount] | $[amount] |
| Avg LTV | [ratio] | [ratio] | [ratio] |

**Performance Metrics:**
| Metric | Superprime (740+) | Prime (660-739) | Subprime (<660) |
|--------|-------------------|-----------------|-----------------|
| Avg Current Balance | $[amount] | $[amount] | $[amount] |
| 30+ DPD Rate | [%] | [%] | [%] |
| Charge-off Rate | [%] | [%] | [%] |
| Prepayment Rate | [%] | [%] | [%] |

## Expected Results
- **Superprime**: ~139 accounts, bureau score ~794
- **Prime**: ~105 accounts, bureau score ~703
- **Subprime**: ~83 accounts, bureau score ~625
- **Total BC mortgages**: ~327 accounts

## Tools You'll Use
1. `filter_mortgage_accounts` - Get account IDs by province and bureau score (Step 1)
2. `create_comparison_cohort` - Create multi-segment cohort (Step 2)
3. `get_comparison_cohort_segments` - Retrieve segment details (Step 3)
4. `get_mortgage_origination_profile_by_cohort_segments` - Bulk origination analysis (Step 4)
5. `get_mortgage_performance_profile_by_cohort_segments` - Bulk performance analysis (Step 5)

## Notes
- The `province` parameter filters by property location (province_or_state field)
- All BC properties have province_or_state="BC"
- Bureau scores at origination are in the field `origination_bureau_score`
- Use the most recent performance snapshot for current balances
