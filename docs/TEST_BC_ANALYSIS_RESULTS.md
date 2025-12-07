# BC Mortgage Analysis Test - Complete Workflow

## Overview
This test demonstrates the complete workflow for analyzing BC mortgage holders across credit bands, exactly as a user would request it through Claude Desktop.

## User Request Simulated
"I want to analyze BC mortgage holders and compare their performance across credit bands. Create a comparison cohort with three segments: 1. Superprime borrowers (bureau score 740+) 2. Prime borrowers (bureau score 660-739) 3. Subprime borrowers (bureau score below 660). For each segment, get the mortgage account IDs in BC. Then compare: Average mortgage balance by credit band, Average origination bureau score, Average origination DTI, Account count per segment."

## Test Results

### Step 1: Filter BC Mortgage Accounts by Credit Band
- **Superprime (740+)**: 139 accounts
- **Prime (660-739)**: 105 accounts
- **Subprime (<660)**: 83 accounts
- **Total**: 327 BC mortgages

### Step 2: Create Comparison Cohort
- Cohort created with 3 segments
- All 327 accounts included
- Filters preserved for each segment

### Step 3: Retrieve Segment Data
- All 3 segments retrieved successfully
- Account IDs available for analysis

### Step 4: Comparative Analysis Results

#### Performance Metrics by Credit Band:

**Superprime (740+)**
- Account Count: 139
- Average Current Balance: $520,903
- Average Bureau Score: 794
- Average DTI: 32.24%

**Prime (660-739)**
- Account Count: 105
- Average Current Balance: $523,663
- Average Bureau Score: 703
- Average DTI: 31.51%

**Subprime (<660)**
- Account Count: 83
- Average Current Balance: $514,975
- Average Bureau Score: 625
- Average DTI: 32.66%

### Key Insights
1. **Balance**: All three segments have similar average balances (~$515K-$524K), with only 1.7% variation
2. **Credit Quality**: Clear separation in bureau scores (794 → 703 → 625)
3. **DTI**: Surprisingly consistent across segments (31.5%-32.7%)

## Tools Used

1. `filter_mortgage_accounts()` - Retrieved account IDs filtered by:
   - Province (BC using province_or_state field)
   - Bureau score ranges for each credit band

2. `create_comparison_cohort()` - Created multi-segment cohort with:
   - Segment names
   - Account IDs per segment
   - Filter criteria preserved

3. `get_comparison_cohort_segments()` - Retrieved segment data for analysis

4. `load_mortgage_originations()` - Got origination data (bureau score, DTI)

5. `load_mortgage_performance()` - Got performance data (current balances)

## Workflow Validation

✅ **All steps completed successfully**
- Province filtering works correctly (BC mortgages identified)
- Credit band segmentation accurate
- Comparison cohort created and retrievable
- Performance metrics calculated across all segments
- Analysis ready for Claude Desktop

## Files
- Test script: `test_bc_mortgage_analysis.py`
- Data used: 327 BC mortgages from 3,000 total mortgages
- Cohort created: Available in `data/cohorts_v2.parquet` and `data/cohort_segments.parquet`
