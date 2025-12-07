# READY-TO-USE Prompt: BC Mortgage Credit Band Comparison

Copy and paste this into Claude Desktop after restarting:

---

I want to analyze mortgage holders in BC and compare their performance across different credit bands.

Please create a comparison cohort with these three segments:

**Segment 1: Superprime Borrowers**
- Use `filter_mortgage_accounts` to get accounts where:
  - province = "BC"
  - min_bureau_score = 740

**Segment 2: Prime Borrowers**  
- Use `filter_mortgage_accounts` to get accounts where:
  - province = "BC"
  - min_bureau_score = 660
  - max_bureau_score = 739

**Segment 3: Subprime Borrowers**
- Use `filter_mortgage_accounts` to get accounts where:
  - province = "BC"
  - max_bureau_score = 659

Once you have the account IDs for each segment, use `create_comparison_cohort` with:
- cohort_name: "BC Mortgage Credit Band Comparison"
- description: "Compare mortgage performance across superprime, prime, and subprime credit bands in BC"
- segments: (the three segments above with their account IDs)

Then retrieve the segments using `get_comparison_cohort_segments` and show me:
1. How many accounts are in each credit band
2. The average loan amount for each band
3. Sample account IDs from each segment

This will help me understand the distribution and characteristics of our BC mortgage portfolio across credit tiers.

---

## What Claude Will Do:

1. **Call `filter_mortgage_accounts(province="BC", min_bureau_score=740)`**
   - Gets superprime account IDs

2. **Call `filter_mortgage_accounts(province="BC", min_bureau_score=660, max_bureau_score=739)`**
   - Gets prime account IDs

3. **Call `filter_mortgage_accounts(province="BC", max_bureau_score=659)`**
   - Gets subprime account IDs

4. **Call `create_comparison_cohort(...)`** with all three segments
   - Returns: `cohort_cmp_20251206_HHMMSS`

5. **Call `get_comparison_cohort_segments(cohort_id)`**
   - Retrieves full segment data

6. **Show you the results** organized by segment

---

## Expected Output:

```
✓ Comparison cohort created: cohort_cmp_20251206_225501

📊 SEGMENT BREAKDOWN:

Superprime (740+):
- 1,333 accounts
- Average loan amount: $468,329
- Sample accounts: M00002, M00006, M00007
- Filters: {province: BC, min_bureau_score: 740}

Prime (660-739):
- 949 accounts
- Average loan amount: $450,278
- Sample accounts: M00003, M00005, M00009
- Filters: {province: BC, min_bureau_score: 660, max_bureau_score: 739}

Subprime (<660):
- 718 accounts  
- Average loan amount: $467,382
- Sample accounts: M00001, M00004, M00008
- Filters: {province: BC, max_bureau_score: 659}

TOTAL: 3,000 mortgage accounts in BC

You can now use cohort_cmp_20251206_225501 in other analysis tools to compare performance metrics across these credit bands.
```

---

## Alternative: Simpler Version (Mass vs Affluent)

If you just want to test the functionality first:

---

Create a comparison cohort to compare Mass vs Affluent clients in Ontario.

**Segment 1: Mass Segment**
- Filter clients where segment = "Mass" and province = "ON"

**Segment 2: Affluent Segment**
- Filter clients where segment = "Affluent" and province = "ON"

Use `create_comparison_cohort` to create this two-segment cohort, then show me summary statistics for each segment.

---

This simpler version uses client IDs instead of account IDs and is easier to set up as a first test!
