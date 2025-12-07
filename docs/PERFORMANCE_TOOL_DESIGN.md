# Performance Analytics Design: Flexible Metric-Based Views

## Design Philosophy

**Key Principle**: Build flexible tools where the **metric is an input parameter**, not hardcoded logic.

### Benefits:
- ✅ Single tool handles multiple metrics (write-off rate, delinquency, balance, etc.)
- ✅ User controls what to measure
- ✅ Easy to add new metrics without new functions
- ✅ Consistent output format across all metrics

---

## Quick Reference: Metric Support Matrix

| Metric | Cards | Mortgages | Dollar Basis | Cumulative | Time Dimensions |
|--------|-------|-----------|--------------|------------|-----------------|
| **writeoff_rate_per_open** | ✅ | ✅ | ✅ | ✅ | MOB, Calendar |
| **delinquency_rate** | ✅ | ✅ | ✅ | ❌ | MOB, Calendar |
| **close_rate_per_open** | ✅ | ✅ | ✅ | ✅ | MOB, Calendar |
| **prepayment_rate** | ❌ | ✅ | ✅ | ✅ | MOB, Calendar |
| **balance** | ✅ | ✅ | ❌ | ❌ | MOB, Calendar |
| **utilization_rate** | ✅ | ❌ | ❌ | ❌ | MOB, Calendar |

### Comparison Dimensions (All Metrics)
- **segment**: Compare cohort segments (e.g., Superprime, Prime, Subprime)
- **vintage_quarter**: Compare quarterly origination vintages (Q1 2024, Q2 2024, etc.)
- **both**: Panel view with segments AND vintages

### Parameter Combinations
- **Units vs Dollars**: For rate metrics, choose count-based or balance-based
- **Period vs Cumulative**: Flow metrics (period) vs stock metrics (cumulative)
- **MOB vs Calendar**: Lifecycle view (MOB) vs point-in-time trends (calendar)

---

## Metric Definitions

### 1. **Write-Off Rate per Open (%)**

#### **Period (Non-Cumulative)**
**Formula**: `(Write-offs in period_t / Open accounts in period_{t-1}) * 100`

**Unit-Based**:
- Numerator: Count of accounts charged off during this period
- Denominator: Count of accounts that were open at the start of this period
- Measures: Loss rate relative to starting cohort size

**Dollar-Based**:
- Numerator: Sum of balances of accounts charged off during this period
- Denominator: Sum of balances of all accounts open at the start of this period
- Measures: Dollar loss rate relative to starting portfolio balance

#### **Cumulative**
**Formula**: `(Cumulative write-offs through period_t / Initial open accounts at period_1) * 100`

**Unit-Based**:
- Numerator: Total count of accounts charged off from period 1 through period t
- Denominator: Count of accounts open at period 1 (initial cohort)
- Measures: Total loss rate since origination

**Dollar-Based**:
- Numerator: Sum of balances of all accounts charged off from period 1 through period t
- Denominator: Sum of initial balances at period 1
- Measures: Cumulative dollar loss rate

**SQL Pseudo-code (Period)**:
```sql
-- Unit-based
SELECT 
    segment_name,
    mob,
    COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END) as writeoff_count,
    LAG(COUNT(*)) OVER (PARTITION BY segment_name ORDER BY mob) as prior_open_count,
    (writeoff_count / NULLIF(prior_open_count, 0)) * 100 as writeoff_rate_units

-- Dollar-based
SELECT 
    segment_name,
    mob,
    SUM(CASE WHEN is_charged_off = 'True' THEN current_balance ELSE 0 END) as writeoff_dollars,
    LAG(SUM(current_balance)) OVER (PARTITION BY segment_name ORDER BY mob) as prior_balance,
    (writeoff_dollars / NULLIF(prior_balance, 0)) * 100 as writeoff_rate_dollars
```

**SQL Pseudo-code (Cumulative)**:
```sql
-- Unit-based cumulative
SELECT 
    segment_name,
    mob,
    SUM(COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END)) 
        OVER (PARTITION BY segment_name ORDER BY mob 
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as cumulative_writeoffs,
    FIRST_VALUE(COUNT(*)) OVER (PARTITION BY segment_name ORDER BY mob) as initial_count,
    (cumulative_writeoffs / NULLIF(initial_count, 0)) * 100 as cumulative_writeoff_rate_units
```

---

### 2. **Delinquency Rate (%)**

#### **Point-in-Time (Always)**
Delinquency is a state, not a flow, so it's measured at a point in time.

**Unit-Based**:
- Numerator: Count of accounts with days_past_due >= 30 at period_t
- Denominator: Count of all open accounts at period_t
- Measures: Current risk level

**Dollar-Based**:
- Numerator: Sum of balances of accounts with days_past_due >= 30
- Denominator: Sum of balances of all open accounts
- Measures: Dollar-weighted delinquency

**SQL Pseudo-code**:
```sql
-- Unit-based
SELECT 
    segment_name,
    mob,
    SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN 1 ELSE 0 END) as dpd_count,
    COUNT(*) as total_count,
    (dpd_count / NULLIF(total_count, 0)) * 100 as delinquency_rate_units

-- Dollar-based
SELECT 
    segment_name,
    mob,
    SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 
        THEN CAST(current_balance AS FLOAT) ELSE 0 END) as dpd_balance,
    SUM(CAST(current_balance AS FLOAT)) as total_balance,
    (dpd_balance / NULLIF(total_balance, 0)) * 100 as delinquency_rate_dollars
```

---

### 3. **Close Rate per Open (%)**

#### **Period (Non-Cumulative)**
**Unit-Based**:
- Numerator: Count of accounts that closed during this period
- Denominator: Count of accounts open at start of period
- Measures: Attrition rate

**Dollar-Based**:
- Numerator: Sum of balances of accounts that closed
- Denominator: Sum of balances at start of period
- Measures: Dollar attrition rate

#### **Cumulative**
**Unit-Based**:
- Numerator: Total count of accounts closed from period 1 through period t
- Denominator: Initial count at period 1
- Measures: Total attrition since origination

**Dollar-Based**:
- Numerator: Cumulative balances of closed accounts
- Denominator: Initial total balance at period 1
- Measures: Cumulative dollar attrition

**Detection**:
- Account present in period_{t-1} but absent in period_t = Closed
- Or: Track last_snapshot_date per account

---

### 4. **Prepayment Rate (%)** (Mortgages only)

#### **Period (Non-Cumulative)**
**Unit-Based**:
- Numerator: Count of accounts with prepayment_amount > 0 in period_t
- Denominator: Count of open accounts in period_t
- Measures: % of accounts making prepayments

**Dollar-Based**:
- Numerator: Total prepayment_amount in period_t
- Denominator: Total scheduled_payment amount in period_t
- Measures: Prepayment $ as % of scheduled payments

#### **Cumulative**
**Unit-Based**:
- Numerator: Cumulative count of unique accounts that made prepayments through period_t
- Denominator: Initial count at period 1
- Measures: % of cohort that has ever prepaid

**Dollar-Based**:
- Numerator: Cumulative prepayment dollars through period_t
- Denominator: Initial total balance at period 1
- Measures: Cumulative prepayment as % of original balance

---

### 5. **Balance**
**Formula**: `Average balance across all open accounts in period_t`

**Logic**:
- Simple average of current_balance for all accounts
- Can also track: Total balance, Median balance
- Not affected by metric_basis or cumulative parameters

---

### 6. **Utilization Rate (%)** (Cards only)
**Formula**: `Average(current_balance / credit_limit) * 100`

**Logic**:
- Average utilization across all open accounts
- Not affected by metric_basis or cumulative parameters

---

## Tool Design: Flexible Metric Parameter

### Function Signature
```python
def get_performance_view(
    cohort_id: str,
    product_type: str,
    metric: str,  # What to measure
    time_dimension: str = "mob",  # NEW: "mob" or "calendar_month"
    metric_basis: str = "units",  # NEW: "units" or "dollars"
    cumulative: bool = False,  # NEW: Cumulative vs period metrics
    comparison_dimension: str = "segment",  # "segment", "vintage_quarter", or "both"
) -> dict:
    """
    Flexible performance view with user-specified metric and aggregation.
    
    Args:
        cohort_id: The comparison cohort ID
        product_type: "card" or "mortgage"
        
        metric: What to measure. Options:
            - "writeoff_rate_per_open"
            - "delinquency_rate"
            - "close_rate_per_open"
            - "prepayment_rate" (mortgages only)
            - "balance"
            - "utilization_rate" (cards only)
        
        time_dimension: Time aggregation
            - "mob": Months on book (vintage analysis)
            - "calendar_month": Calendar months (point-in-time trends)
        
        metric_basis: For rates, use count or dollar basis
            - "units": Count-based (number of accounts)
            - "dollars": Dollar-based (balance amounts)
            - Note: Only applicable to writeoff_rate, delinquency_rate, close_rate, prepayment_rate
        
        cumulative: Calculate cumulative metrics
            - False: Period-over-period (flow)
            - True: Cumulative from MOB 1 or first month (stock)
            - Note: Applicable to writeoff_rate, close_rate, prepayment_rate
        
        comparison_dimension: How to split the data
            - "segment": Compare across cohort segments (Superprime, Prime, Subprime)
            - "vintage_quarter": Compare across quarterly vintages (Q1 2024, Q2 2024, etc.)
            - "both": Panel view with segments AND vintages
    
    Returns:
        Dictionary with metric values for each comparison group across time
    
    Examples:
        # 1. MOB-based unit write-off rates by segment (period)
        get_performance_view(
            cohort_id="cohort_123",
            product_type="card",
            metric="writeoff_rate_per_open",
            time_dimension="mob",
            metric_basis="units",
            cumulative=False,
            comparison_dimension="segment"
        )
        
        # 2. Cumulative dollar write-off rates by vintage quarter
        get_performance_view(
            cohort_id="cohort_123",
            product_type="card",
            metric="writeoff_rate_per_open",
            time_dimension="mob",
            metric_basis="dollars",
            cumulative=True,
            comparison_dimension="vintage_quarter"
        )
        
        # 3. Calendar month delinquency trends by segment
        get_performance_view(
            cohort_id="cohort_123",
            product_type="card",
            metric="delinquency_rate",
            time_dimension="calendar_month",
            metric_basis="units",
            comparison_dimension="segment"
        )
    """
```

---

## Time Dimension Options

### 1. Months on Book (MOB) - Vintage Analysis
**Use Case**: Understand how performance evolves over account lifetime

**Logic**:
- MOB 1 = First month after origination
- MOB 3 = Third month after origination
- Aligns accounts by relative age, regardless of calendar date

**Benefits**:
- Compare cohorts at same maturity stage
- Identify lifecycle patterns (early vs late risk)
- Essential for new product/underwriting assessment

**Example Insight**: 
"Superprime accounts at MOB 6 have 0.25% write-off rate vs 1.28% for Subprime"

### 2. Calendar Month - Point-in-Time Trends
**Use Case**: Understand how segments perform across calendar time

**Logic**:
- 2024-01 = All accounts' performance in January 2024
- 2024-06 = All accounts' performance in June 2024
- Mixes accounts of different ages (MOBs) within same calendar period

**Benefits**:
- Detect seasonal patterns (holiday spending, tax season)
- Identify macro trends (economic downturn, rate changes)
- Compare segment behavior in same time period
- Monitor current portfolio health

**Example Insights**:
- "Subprime delinquency spiked in March 2024 while Superprime remained flat - potential economic stress signal"
- "All segments showed higher balances in Q4 2024 (holiday season)"
- "Prime segment improved from Jan to Nov 2024 while Subprime deteriorated"

**Calendar Month vs MOB**:
```
Calendar Month View:
- Jan 2024: Mix of accounts at MOB 1, 3, 6, 12, etc.
- Shows: "How did segments perform in January?"

MOB View:
- MOB 6: Accounts from different calendar months all at 6 months age
- Shows: "How do segments perform at 6 months maturity?"
```

## Vintage Quarter Logic

### Quarterly Vintage Definition
**Vintage Quarter** = Quarter when account was originated

**Example**:
- Q1 2024 Vintage: Accounts originated Jan-Mar 2024
- Q2 2024 Vintage: Accounts originated Apr-Jun 2024
- Q3 2024 Vintage: Accounts originated Jul-Sep 2024
- Q4 2024 Vintage: Accounts originated Oct-Dec 2024

**Join Logic**:
```sql
-- Add vintage_quarter to each account
SELECT 
    account_id,
    origination_date,
    CONCAT('Q', QUARTER(origination_date), ' ', YEAR(origination_date)) as vintage_quarter
FROM card_origination_drivers
```

### Comparison Modes

#### Mode 1: Segment Comparison (Default)
Compare credit bands across MOB
```python
{
  "comparison_dimension": "segment",
  "metric": "writeoff_rate_per_open",
  "data": {
    "Superprime (740+)": {
      "mob_1": 0.05,
      "mob_3": 0.12,
      "mob_6": 0.25,
      ...
    },
    "Prime (660-739)": {
      "mob_1": 0.15,
      "mob_3": 0.35,
      ...
    },
    "Subprime (<660)": {
      "mob_1": 0.45,
      ...
    }
  }
}
```

#### Mode 2: Vintage Quarter Comparison
Compare origination quarters across MOB
```python
{
  "comparison_dimension": "vintage_quarter",
  "metric": "writeoff_rate_per_open",
  "data": {
    "Q1 2024": {
      "mob_1": 0.18,
      "mob_3": 0.42,
      "mob_6": 0.68,
      "mob_9": 0.95,
      ...
    },
    "Q2 2024": {
      "mob_1": 0.15,
      "mob_3": 0.38,
      "mob_6": 0.62,
      ...
    },
    "Q3 2024": {
      "mob_1": 0.12,
      "mob_3": 0.35,
      ...
    }
  }
}
```

#### Mode 3: Panel View (Segment x Vintage)
Compare both dimensions in a panel
```python
{
  "comparison_dimension": "both",
  "metric": "writeoff_rate_per_open",
  "data": {
    "Superprime (740+)": {
      "Q1 2024": {"mob_1": 0.02, "mob_3": 0.05, ...},
      "Q2 2024": {"mob_1": 0.03, "mob_3": 0.06, ...},
      "Q3 2024": {"mob_1": 0.02, "mob_3": 0.04, ...}
    },
    "Prime (660-739)": {
      "Q1 2024": {"mob_1": 0.08, "mob_3": 0.18, ...},
      "Q2 2024": {"mob_1": 0.07, "mob_3": 0.16, ...},
      ...
    }
  }
}
```

---

## Metric Calculation Strategy

### Metric Registry Pattern
Define each metric once with its calculation logic:

```python
METRIC_DEFINITIONS = {
    "writeoff_rate_per_open": {
        "name": "Write-off Rate per Open",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": True,
        "products": ["card", "mortgage"],
        
        # Period (non-cumulative)
        "period": {
            "units": {
                "numerator": "COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END)",
                "denominator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(CASE WHEN is_charged_off = 'True' THEN CAST(current_balance AS FLOAT) ELSE 0 END)",
                "denominator": "LAG(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        },
        
        # Cumulative
        "cumulative": {
            "units": {
                "numerator": "SUM(COUNT(CASE WHEN is_charged_off = 'True' THEN 1 END)) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(SUM(CASE WHEN is_charged_off = 'True' THEN CAST(current_balance AS FLOAT) ELSE 0 END)) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "delinquency_rate": {
        "name": "30+ DPD Rate",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": False,  # Point-in-time only
        "products": ["card", "mortgage"],
        
        "period": {
            "units": {
                "numerator": "SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN 1 ELSE 0 END)",
                "denominator": "COUNT(*)"
            },
            "dollars": {
                "numerator": "SUM(CASE WHEN CAST(days_past_due AS INT) >= 30 THEN CAST(current_balance AS FLOAT) ELSE 0 END)",
                "denominator": "SUM(CAST(current_balance AS FLOAT))"
            }
        }
    },
    
    "close_rate_per_open": {
        "name": "Close Rate per Open",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": True,
        "products": ["card", "mortgage"],
        
        "period": {
            "units": {
                "numerator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field}) - COUNT(*)",
                "denominator": "LAG(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "LAG(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field}) - SUM(CAST(current_balance AS FLOAT))",
                "denominator": "LAG(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        },
        
        "cumulative": {
            "units": {
                "numerator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field}) - COUNT(*)",
                "denominator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "FIRST_VALUE(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field}) - SUM(CAST(current_balance AS FLOAT))",
                "denominator": "FIRST_VALUE(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "prepayment_rate": {
        "name": "Prepayment Rate",
        "unit": "%",
        "supports_dollar_basis": True,
        "supports_cumulative": True,
        "products": ["mortgage"],
        
        "period": {
            "units": {
                "numerator": "SUM(CASE WHEN CAST(prepayment_amount AS FLOAT) > 0 THEN 1 ELSE 0 END)",
                "denominator": "COUNT(*)"
            },
            "dollars": {
                "numerator": "SUM(CAST(prepayment_amount AS FLOAT))",
                "denominator": "SUM(CAST(scheduled_payment AS FLOAT))"
            }
        },
        
        "cumulative": {
            "units": {
                "numerator": "COUNT(DISTINCT CASE WHEN CAST(prepayment_amount AS FLOAT) > 0 THEN account_id END) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(COUNT(*)) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            },
            "dollars": {
                "numerator": "SUM(SUM(CAST(prepayment_amount AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)",
                "denominator": "FIRST_VALUE(SUM(CAST(current_balance AS FLOAT))) OVER (PARTITION BY {groupby} ORDER BY {time_field})"
            }
        }
    },
    
    "balance": {
        "name": "Average Balance",
        "unit": "$",
        "supports_dollar_basis": False,
        "supports_cumulative": False,
        "products": ["card", "mortgage"],
        
        "period": {
            "calculation": "AVG(CAST(current_balance AS FLOAT))"
        }
    },
    
    "utilization_rate": {
        "name": "Average Utilization",
        "unit": "%",
        "supports_dollar_basis": False,
        "supports_cumulative": False,
        "products": ["card"],
        
        "period": {
            "calculation": "AVG(CAST(utilization_rate AS FLOAT) * 100)"
        }
    }
}
```

### Dynamic SQL Generation
```python
def build_metric_sql(
    metric: str, 
    product_type: str, 
    time_dimension: str,
    metric_basis: str,
    cumulative: bool,
    groupby_fields: list
) -> str:
    """Generate SQL query based on metric definition and parameters."""
    
    metric_def = METRIC_DEFINITIONS[metric]
    
    # Validate metric is supported for this product
    if product_type not in metric_def["products"]:
        raise ValueError(f"{metric} not supported for {product_type}")
    
    # Validate metric_basis is supported
    if metric_basis == "dollars" and not metric_def.get("supports_dollar_basis", False):
        raise ValueError(f"{metric} does not support dollar basis")
    
    # Validate cumulative is supported
    if cumulative and not metric_def.get("supports_cumulative", False):
        raise ValueError(f"{metric} does not support cumulative calculation")
    
    # Determine time field
    time_field = "months_on_book" if time_dimension == "mob" else "snapshot_date"
    
    # Build GROUP BY clause
    groupby_str = ", ".join(groupby_fields + [time_field])
    
    # Get metric calculation based on cumulative/basis
    if "calculation" in metric_def.get("period", {}):
        # Simple calculation (balance, utilization)
        select_expr = f"{metric_def['period']['calculation']} as metric_value"
    else:
        # Ratio calculation (rates)
        calc_type = "cumulative" if cumulative else "period"
        calc_def = metric_def[calc_type][metric_basis]
        
        num = calc_def["numerator"].format(groupby=", ".join(groupby_fields), time_field=time_field)
        den = calc_def["denominator"].format(groupby=", ".join(groupby_fields), time_field=time_field)
        
        select_expr = f"({num}::FLOAT / NULLIF({den}, 0)) * 100 as metric_value"
    
    # Add time-specific fields
    if time_dimension == "mob":
        time_select = f"CAST({time_field} AS INT) as mob"
    else:
        time_select = f"{time_field} as calendar_month"
    
    # Generate full SQL
    sql = f"""
    SELECT 
        {", ".join(groupby_fields)},
        {time_select},
        COUNT(*) as account_count,
        {select_expr}
    FROM performance_with_metadata
    GROUP BY {groupby_str}
    ORDER BY {", ".join(groupby_fields)}, {time_field}
    """
    
    return sql


def validate_parameters(
    metric: str,
    time_dimension: str,
    metric_basis: str,
    cumulative: bool,
    product_type: str
) -> dict:
    """Validate parameter combinations and return warnings/errors."""
    
    errors = []
    warnings = []
    
    metric_def = METRIC_DEFINITIONS.get(metric)
    if not metric_def:
        errors.append(f"Unknown metric: {metric}")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    # Check product support
    if product_type not in metric_def["products"]:
        errors.append(f"{metric} not available for {product_type}")
    
    # Check dollar basis support
    if metric_basis == "dollars" and not metric_def.get("supports_dollar_basis", False):
        errors.append(f"{metric} does not support dollar-based calculation")
    
    # Check cumulative support
    if cumulative and not metric_def.get("supports_cumulative", False):
        errors.append(f"{metric} does not support cumulative calculation")
    
    # Warnings for uncommon combinations
    if time_dimension == "calendar_month" and cumulative:
        warnings.append("Cumulative metrics with calendar_month dimension may be confusing. Consider using MOB dimension.")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }
```

---

## DuckDB Query Structure

### Base CTE: Join Performance + Origination + Cohort
```sql
WITH performance_with_metadata AS (
    SELECT 
        p.*,
        cs.segment_name,
        o.origination_date,
        CONCAT('Q', QUARTER(o.origination_date), ' ', YEAR(o.origination_date)) as vintage_quarter
    FROM 
        read_parquet('card_performance_snapshots.parquet') p
        INNER JOIN read_parquet('cohort_segments.parquet') cs 
            ON p.account_id = cs.account_id
        INNER JOIN read_parquet('card_origination_drivers.parquet') o 
            ON p.account_id = o.account_id
    WHERE 
        cs.cohort_id = ?
)
```

### Query for Segment Comparison
```sql
SELECT 
    segment_name,
    months_on_book,
    COUNT(*) as account_count,
    <METRIC_CALCULATION>
FROM performance_with_metadata
GROUP BY segment_name, months_on_book
ORDER BY segment_name, CAST(months_on_book AS INT)
```

### Query for Vintage Quarter Comparison
```sql
SELECT 
    vintage_quarter,
    months_on_book,
    COUNT(*) as account_count,
    <METRIC_CALCULATION>
FROM performance_with_metadata
GROUP BY vintage_quarter, months_on_book
ORDER BY vintage_quarter, CAST(months_on_book AS INT)
```

### Query for Panel (Segment x Vintage)
```sql
SELECT 
    segment_name,
    vintage_quarter,
    months_on_book,
    COUNT(*) as account_count,
    <METRIC_CALCULATION>
FROM performance_with_metadata
GROUP BY segment_name, vintage_quarter, months_on_book
ORDER BY segment_name, vintage_quarter, CAST(months_on_book AS INT)
```

---

## Output Format

### Standard Response Structure
```python
{
    "cohort_id": "cohort_cmp_123",
    "product_type": "card",
    "metric": "writeoff_rate_per_open",
    "metric_name": "Write-off Rate per Open",
    "metric_unit": "%",
    "metric_basis": "units",  # or "dollars"
    "cumulative": False,  # or True
    "time_dimension": "mob",  # or "calendar_month"
    "comparison_dimension": "segment",  # or "vintage_quarter" or "both"
    "observation_period": "2024-01 to 2024-11",
    
    "data": {
        "Superprime (740+)": {
            "mob_1": {"value": 0.05, "account_count": 1505},
            "mob_3": {"value": 0.12, "account_count": 1498},
            "mob_6": {"value": 0.25, "account_count": 1485},
            ...
        },
        "Prime (660-739)": {...},
        "Subprime (<660)": {...}
    },
    
    "summary": {
        "total_accounts": 4000,
        "time_range": [1, 12],  # MOB range or calendar month range
        "comparison_groups": 3
    },
    
    "insights": [
        "Superprime write-off rate at MOB 6 is 5x lower than Subprime (0.25% vs 1.28%)",
        "Write-off rates stabilize after MOB 9 across all segments",
        "Prime segment shows unexpected spike at MOB 4 (0.45% vs 0.22% at MOB 3)"
    ]
}
```

### Calendar Month Output Example
```python
{
    "cohort_id": "cohort_cmp_123",
    "product_type": "card",
    "metric": "delinquency_rate",
    "metric_basis": "units",
    "time_dimension": "calendar_month",
    "comparison_dimension": "segment",
    
    "data": {
        "Superprime (740+)": {
            "2024-01": {"value": 0.8, "account_count": 1505},
            "2024-02": {"value": 0.7, "account_count": 1508},
            "2024-03": {"value": 0.9, "account_count": 1510},
            "2024-11": {"value": 0.6, "account_count": 1520}
        },
        "Subprime (<660)": {
            "2024-01": {"value": 3.2, "account_count": 1422},
            "2024-02": {"value": 3.5, "account_count": 1418},
            "2024-03": {"value": 4.8, "account_count": 1410},  # Spike!
            "2024-11": {"value": 3.9, "account_count": 1398}
        }
    },
    
    "insights": [
        "Subprime delinquency spiked to 4.8% in March 2024 (1.6pp above Feb)",
        "Superprime remained stable throughout 2024 (0.6%-0.9% range)",
        "All segments showed improvement from peak (Mar) to current (Nov)"
    ]
}
```

### Cumulative Output Example
```python
{
    "cohort_id": "cohort_cmp_123",
    "product_type": "card",
    "metric": "writeoff_rate_per_open",
    "metric_basis": "dollars",
    "cumulative": True,
    "time_dimension": "mob",
    
    "data": {
        "Superprime (740+)": {
            "mob_1": {"value": 0.05, "account_count": 1505},
            "mob_3": {"value": 0.18, "account_count": 1498},  # Cumulative: 0.05 + 0.06 + 0.07
            "mob_6": {"value": 0.45, "account_count": 1485},  # Total through MOB 6
            "mob_12": {"value": 1.12, "account_count": 1465}  # Total through MOB 12
        },
        "Subprime (<660)": {
            "mob_1": {"value": 0.45, "account_count": 1422},
            "mob_3": {"value": 1.88, "account_count": 1398},
            "mob_6": {"value": 4.52, "account_count": 1365},
            "mob_12": {"value": 9.85, "account_count": 1290}  # 9.85% cumulative loss rate
        }
    },
    
    "insights": [
        "Cumulative dollar write-off rate at MOB 12: Subprime 9.85% vs Superprime 1.12% (8.7x)",
        "Subprime reaches 4.5% loss rate by MOB 6, while Superprime takes full 12 months to reach 1.1%",
        "Loss curves flatten after MOB 9 for all segments"
    ]
}
```

---

## API Functions (Hybrid Approach)

### Design Rationale
For agentic workflows, we use **3 focused tools** with clear intents, backed by a single flexible internal implementation.

**Benefits**:
- ✅ Clear tool names guide agent selection
- ✅ Reduced parameter complexity per tool
- ✅ Natural language mapping (user intent → tool)
- ✅ Single source of truth (shared implementation)
- ✅ Better error prevention (design over validation)

---

### Tool 1: Vintage Performance (70% of queries)
```python
@mcp.tool()
def get_vintage_performance(
    cohort_id: str,
    product_type: str,
    metric: str,
    metric_basis: str = "units",
    cumulative: bool = False,
    comparison_dimension: str = "segment"
) -> dict:
    """
    Analyze how cohort segments perform across months on book (MOB).
    
    This shows lifecycle patterns - how accounts perform at same maturity stage
    regardless of calendar date.
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        metric: What to measure
            - writeoff_rate_per_open: Write-off rate as % of prior MOB open accounts
            - delinquency_rate: % of accounts 30+ DPD
            - close_rate_per_open: Close/attrition rate
            - prepayment_rate: % making prepayments (mortgages only)
            - balance: Average current balance
            - utilization_rate: Average utilization (cards only)
        metric_basis: "units" (count-based) or "dollars" (balance-based)
        cumulative: False for period metrics, True for cumulative totals
        comparison_dimension: 
            - "segment": Compare cohort segments (Superprime, Prime, Subprime)
            - "vintage_quarter": Compare quarterly vintages (Q1 2024, Q2 2024, etc.)
            - "both": Panel view with segments AND vintages
    
    Returns:
        Dictionary with MOB-based curves for each comparison group
    
    Use Cases:
        - Compare credit band risk curves
        - Assess origination quality by vintage
        - Understand early vs late stage risk patterns
        - Calculate cumulative loss rates
    
    Examples:
        # Period write-off rates by segment
        get_vintage_performance(
            cohort_id="cohort_123",
            product_type="card",
            metric="writeoff_rate_per_open",
            metric_basis="units",
            cumulative=False,
            comparison_dimension="segment"
        )
        
        # Cumulative dollar losses by vintage quarter
        get_vintage_performance(
            cohort_id="cohort_123",
            product_type="card",
            metric="writeoff_rate_per_open",
            metric_basis="dollars",
            cumulative=True,
            comparison_dimension="vintage_quarter"
        )
    """
    return _get_performance_view(
        cohort_id=cohort_id,
        product_type=product_type,
        metric=metric,
        time_dimension="mob",  # Fixed: MOB-based analysis
        metric_basis=metric_basis,
        cumulative=cumulative,
        comparison_dimension=comparison_dimension
    )


### Tool 2: Calendar Trends (20% of queries)
```python
@mcp.tool()
def get_calendar_performance_trends(
    cohort_id: str,
    product_type: str,
    metric: str,
    metric_basis: str = "units",
    comparison_dimension: str = "segment"
) -> dict:
    """
    Track how cohort segments perform month-over-month in calendar time.
    
    This shows point-in-time trends - how segments perform in the same calendar
    period, mixing accounts of different ages (MOBs).
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        metric: What to measure (same options as get_vintage_performance)
        metric_basis: "units" (count-based) or "dollars" (balance-based)
        comparison_dimension: 
            - "segment": Compare cohort segments
            - "vintage_quarter": Compare quarterly vintages
            - "both": Panel view
    
    Returns:
        Dictionary with calendar month trends for each comparison group
    
    Use Cases:
        - Detect seasonal patterns (Q4 holiday spending, tax season)
        - Monitor current portfolio health
        - Identify macro trends (economic downturn, rate changes)
        - Compare segment behavior in same time period
    
    Examples:
        # Delinquency rates month-over-month
        get_calendar_performance_trends(
            cohort_id="cohort_123",
            product_type="card",
            metric="delinquency_rate",
            metric_basis="units",
            comparison_dimension="segment"
        )
        # Insight: "Subprime spiked in March while Superprime stayed flat"
        
        # Balance trends across 2024
        get_calendar_performance_trends(
            cohort_id="cohort_123",
            product_type="card",
            metric="balance",
            comparison_dimension="segment"
        )
        # Insight: "All segments grew balances, but Prime grew fastest (+22%)"
    
    Note: Cumulative metrics not supported (use get_vintage_performance for cumulative)
    """
    return _get_performance_view(
        cohort_id=cohort_id,
        product_type=product_type,
        metric=metric,
        time_dimension="calendar_month",  # Fixed: Calendar-based analysis
        metric_basis=metric_basis,
        cumulative=False,  # Fixed: No cumulative for calendar trends
        comparison_dimension=comparison_dimension
    )


### Tool 3: Current Snapshot (10% of queries)
```python
@mcp.tool()
def get_current_cohort_snapshot(
    cohort_id: str,
    product_type: str,
    as_of_date: Optional[str] = None
) -> dict:
    """
    Get comprehensive performance snapshot for all segments in cohort.
    
    Returns multiple key metrics as of a specific date for quick health check.
    
    Args:
        cohort_id: Comparison cohort ID
        product_type: "card" or "mortgage"
        as_of_date: Date in YYYY-MM-DD format (defaults to latest available)
    
    Returns:
        Dictionary with comprehensive metrics for each segment:
        - active_accounts: Count of open accounts
        - delinquency_rate_units: % of accounts 30+ DPD
        - delinquency_rate_dollars: % of balance 30+ DPD
        - avg_balance: Average current balance
        - total_balance: Total portfolio balance
        - utilization_rate: Average utilization (cards)
        - current_ltv: Average LTV (mortgages)
        - period_writeoffs: Accounts charged off this month
        - period_closes: Accounts closed this month
    
    Use Cases:
        - Executive dashboards
        - Month-end reporting
        - Quick health check
        - Cross-segment comparison
    
    Example:
        snapshot = get_current_cohort_snapshot(
            cohort_id="cohort_123",
            product_type="card",
            as_of_date="2024-11-30"
        )
        # Returns all key metrics for all segments as of Nov 30
    """
    # Implementation gets multiple metrics at once for specified date
```

---

### Internal Implementation (Not Exposed)
```python
def _get_performance_view(
    cohort_id: str,
    product_type: str,
    metric: str,
    time_dimension: str,
    metric_basis: str,
    cumulative: bool,
    comparison_dimension: str
) -> dict:
    """
    Core implementation shared by all tools.
    
    This function contains all the complex logic for:
    - Dynamic SQL generation
    - Metric calculation
    - Parameter validation
    - Insight generation
    
    Not exposed as MCP tool - used internally by the 3 focused tools.
    """
```

### Helper Functions
```python
@mcp.tool()
def get_available_metrics(product_type: str) -> dict:
    """
    List all available metrics for a product type.
    
    Returns:
        Dictionary with metric definitions including:
        - name: Display name
        - unit: Measurement unit (%, $, etc.)
        - supports_dollar_basis: True if dollar-based calculation available
        - supports_cumulative: True if cumulative calculation available
        - description: What the metric measures
        - formula: How it's calculated
    
    Example:
        metrics = get_available_metrics("card")
        # Returns all metrics available for cards with their properties
    """
    
@mcp.tool()
def validate_performance_view_params(
    metric: str,
    product_type: str,
    time_dimension: str,
    metric_basis: str,
    cumulative: bool
) -> dict:
    """
    Validate parameter combination before running query.
    
    Returns:
        {
            "valid": bool,
            "errors": [list of error messages],
            "warnings": [list of warning messages],
            "suggestion": "Alternative parameter recommendation if invalid"
        }
    
    Example:
        validation = validate_performance_view_params(
            metric="utilization_rate",
            product_type="card",
            time_dimension="mob",
            metric_basis="dollars",  # INVALID - utilization doesn't support dollar basis
            cumulative=True  # INVALID - utilization doesn't support cumulative
        )
        # Returns: {"valid": False, "errors": [...], "suggestion": "Use metric_basis='units', cumulative=False"}
    """
```

---

## Example Usage

### Example 1: Period Write-off Rate by Segment (MOB, Units)
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="writeoff_rate_per_open",
    time_dimension="mob",
    metric_basis="units",
    cumulative=False,
    comparison_dimension="segment"
)

# Produces MOB curves: Period-over-period write-off rates
# Shows: How many accounts charge off each month by segment
```

### Example 2: Cumulative Dollar Write-off Rate by Vintage Quarter
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="writeoff_rate_per_open",
    time_dimension="mob",
    metric_basis="dollars",
    cumulative=True,
    comparison_dimension="vintage_quarter"
)

# Shows: Total $ loss rate accumulated by each vintage through each MOB
# Compares: Which quarters originated better/worse portfolios
```

### Example 3: Calendar Month Delinquency Trends (Units)
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="delinquency_rate",
    time_dimension="calendar_month",
    metric_basis="units",
    cumulative=False,
    comparison_dimension="segment"
)

# Shows: How segment delinquency rates evolved month-over-month in 2024
# Insight: "Subprime spiked in March, Superprime remained flat"
```

### Example 4: Dollar-Based Delinquency by Segment (MOB)
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="delinquency_rate",
    time_dimension="mob",
    metric_basis="dollars",
    cumulative=False,
    comparison_dimension="segment"
)

# Shows: Dollar-weighted delinquency rates by MOB
# Reveals: If high-balance accounts are more/less delinquent
```

### Example 5: Cumulative Close Rate (Units) by Segment
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="close_rate_per_open",
    time_dimension="mob",
    metric_basis="units",
    cumulative=True,
    comparison_dimension="segment"
)

# Shows: Total % of original cohort that has closed by each MOB
# Insight: "By MOB 12, 15% of Superprime closed vs 8% of Subprime"
```

### Example 6: Cumulative Prepayment Rate (Dollars) - Mortgages
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="mortgage",
    metric="prepayment_rate",
    time_dimension="mob",
    metric_basis="dollars",
    cumulative=True,
    comparison_dimension="segment"
)

# Shows: Cumulative prepayment $ as % of original balance
# Insight: "Superprime has prepaid 18% of original balance by MOB 12"
```

### Example 7: Balance Trends by Calendar Month
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="balance",
    time_dimension="calendar_month",
    comparison_dimension="segment"
)

# Shows: How average balances changed month-over-month in 2024
# Insight: "All segments grew balances from Jan to Nov, but Prime grew fastest (+22%)"
```

### Example 8: Panel View - Delinquency by Segment x Vintage
```python
result = get_performance_view(
    cohort_id="cohort_cmp_123",
    product_type="card",
    metric="delinquency_rate",
    time_dimension="mob",
    metric_basis="units",
    cumulative=False,
    comparison_dimension="both"
)

# Produces panel: Each segment's quarterly vintages and their DPD rates by MOB
# Insight: "Q1 2024 Prime vintage performs worse than Q3 2024 Prime at same MOB"
```

---

## Implementation Order

### Phase 1: Core Infrastructure ⚙️
1. ✅ Define metric registry (METRIC_DEFINITIONS)
2. ✅ Build dynamic SQL generator (_build_metric_sql)
3. ✅ Create shared implementation (_get_performance_view)
4. ✅ Implement parameter validation

### Phase 2: Tool 1 - Vintage Performance 📊
5. ✅ Implement get_vintage_performance()
6. ✅ Test with writeoff_rate_per_open (units, period)
7. ✅ Test with writeoff_rate_per_open (dollars, period)
8. ✅ Test with writeoff_rate_per_open (units, cumulative)
9. ✅ Test with delinquency_rate (units & dollars)
10. ✅ Test with balance metric
11. ✅ Add vintage_quarter comparison dimension
12. ✅ Test panel view (segment x vintage)

### Phase 3: Tool 2 - Calendar Trends 📅
13. ✅ Implement get_calendar_performance_trends()
14. ✅ Test calendar month delinquency trends
15. ✅ Test calendar month balance trends
16. ✅ Validate no cumulative support (design enforcement)

### Phase 4: Tool 3 - Current Snapshot 📸
17. ✅ Implement get_current_cohort_snapshot()
18. ✅ Return multiple metrics at once
19. ✅ Test with Ontario cards cohort

### Phase 5: Additional Metrics 🎯
20. ✅ Implement close_rate_per_open
21. ✅ Implement prepayment_rate (mortgages)
22. ✅ Implement utilization_rate (cards)
23. ✅ Validate all metric calculations

### Phase 6: Insights & Polish ✨
24. ✅ Add auto-generated insights
25. ✅ Add cross-segment comparisons
26. ✅ Create comprehensive test suite
27. ✅ Documentation and examples

---

## Validation Strategy

### Test Cases:
1. **Ontario Cards Cohort** (4,000 accounts)
   - Compare Superprime/Prime/Subprime write-off rates
   - Validate rates are monotonically increasing with MOB
   - Check that Superprime < Prime < Subprime

2. **Quarterly Vintages**
   - Ensure Q1 2024 has 12 MOBs (oldest vintage)
   - Ensure Q4 2024 has 2-3 MOBs (newest vintage)
   - Validate vintage curves don't cross unexpectedly

3. **Metric Calculations**
   - Write-off rate: Manually check MOB 3 calculation
   - Close rate: Verify account count decreases match
   - Balance: Compare to simple average query

---

## Next Steps

**Recommended Implementation Order:**
1. ✅ Build metric registry with 3 core metrics
2. ✅ Implement `get_vintage_performance()` with segment comparison
3. ✅ Test with Ontario cards cohort
4. ✅ Add vintage_quarter dimension
5. ✅ Implement panel view (both dimensions)

**Should we start implementing `get_vintage_performance()` with the flexible metric parameter?**
