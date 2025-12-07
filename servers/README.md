# MCP Analyst Servers

This directory contains Model Context Protocol (MCP) servers for the Retail Lending Portfolio Analysis architecture. Each server wraps a specific dataset and provides tools for querying and analyzing the data.

## Server Overview

### 1. Client & Cohort Server (`client_cohort_server.py`)
**Dataset:** `master_clients.csv` (10,000 clients)

**Tools:**
- `describe_client_schema()` - Returns schema for client table
- `get_client_by_id(client_id)` - Get profile for a specific client
- `get_clients_summary(segment, province_group, age_band)` - Aggregated client statistics

**Example:**
```python
# Get client details
get_client_by_id(client_id="C00001")

# Get summary for Mass segment in Ontario
get_clients_summary(segment="Mass", province_group="Ontario")
```

### 2. Client Risk & Macro Server (`client_risk_server.py`)
**Dataset:** `client_risk_macro.csv` (120,000 records - 10K clients × 12 months)

**Tools:**
- `describe_risk_macro_schema()` - Returns schema for risk/macro table
- `get_client_risk_timeseries(client_id, start_date, end_date)` - Time series for a client
- `get_cohort_risk_summary(segment, snapshot_date)` - Aggregated risk stats for cohort

**Example:**
```python
# Get risk time series for a client
get_client_risk_timeseries(client_id="C00001", start_date="2024-01-01")

# Get risk summary for a date
get_cohort_risk_summary(snapshot_date="2024-11-01")
```

### 3. Credit Card Origination Server (`card_origination_server.py`)
**Dataset:** `card_origination_drivers.csv` (8,000 accounts)

**Tools:**
- `describe_card_origination_schema()` - Returns schema for card origination
- `get_card_origination_by_account(account_id)` - Get origination details for account
- `get_card_originations_by_client(client_id)` - Get all cards for a client
- `get_card_origination_summary(card_type, channel, start_date, end_date)` - Summary stats

**Example:**
```python
# Get origination details for an account
get_card_origination_by_account(account_id="A00001")

# Get all cards for a client
get_card_originations_by_client(client_id="C00001")

# Summary for Travel cards originated via Online channel
get_card_origination_summary(card_type="Travel", channel="Online")
```

### 4. Credit Card Performance Server (`card_performance_server.py`)
**Dataset:** `card_performance_snapshots.csv` (96,000 records - 8K accounts × 12 months)

**Tools:**
- `describe_card_performance_schema()` - Returns schema for card performance
- `get_card_performance_by_account(account_id, start_date, end_date)` - Performance history
- `get_card_performance_snapshot(account_id, snapshot_date)` - Performance at a specific date
- `get_card_performance_summary(snapshot_date)` - Portfolio-level summary

**Example:**
```python
# Get performance history for an account
get_card_performance_by_account(account_id="A00001")

# Get snapshot for a specific date
get_card_performance_snapshot(account_id="A00001", snapshot_date="2024-11-01")

# Portfolio summary
get_card_performance_summary(snapshot_date="2024-11-01")
```

### 5. Mortgage Origination Server (`mortgage_origination_server.py`)
**Dataset:** `mortgage_origination_drivers.csv` (3,000 accounts)

**Tools:**
- `describe_mortgage_origination_schema()` - Returns schema for mortgage origination
- `get_mortgage_origination_by_account(account_id)` - Get origination details for account
- `get_mortgage_originations_by_client(client_id)` - Get all mortgages for a client
- `get_mortgage_origination_summary(property_type, occupancy, start_date, end_date)` - Summary stats

**Example:**
```python
# Get origination details for a mortgage
get_mortgage_origination_by_account(account_id="M00001")

# Summary for owner-occupied single family homes
get_mortgage_origination_summary(property_type="Single Family", occupancy="Owner Occupied")
```

### 6. Mortgage Performance Server (`mortgage_performance_server.py`)
**Dataset:** `mortgage_performance_snapshots.csv` (36,000 records - 3K accounts × 12 months)

**Tools:**
- `describe_mortgage_performance_schema()` - Returns schema for mortgage performance
- `get_mortgage_performance_by_account(account_id, start_date, end_date)` - Performance history
- `get_mortgage_performance_snapshot(account_id, snapshot_date)` - Performance at a specific date
- `get_mortgage_performance_summary(snapshot_date)` - Portfolio-level summary

**Example:**
```python
# Get performance history for a mortgage
get_mortgage_performance_by_account(account_id="M00001")

# Portfolio summary
get_mortgage_performance_summary(snapshot_date="2024-11-01")
```

## Running a Server

Each server can be run independently using FastMCP:

```bash
# Activate virtual environment first
.\.venv\Scripts\activate

# Run a server (example: Client & Cohort Server)
cd "Code Examples\mcp-analyst\servers"
python client_cohort_server.py
```

## Testing a Server

You can test the tools using a simple Python script:

```python
from client_cohort_server import get_client_by_id, get_clients_summary

# Test getting a specific client
result = get_client_by_id("C00001")
print(result)

# Test summary for Mass segment
summary = get_clients_summary(segment="Mass")
print(summary)
```

## Data Files

All servers read from CSV files in the `../data/` directory:
- `master_clients.csv` - 10,000 clients
- `client_risk_macro.csv` - 120,000 risk snapshots
- `card_origination_drivers.csv` - 8,000 card accounts
- `card_performance_snapshots.csv` - 96,000 card performance records
- `mortgage_origination_drivers.csv` - 3,000 mortgage accounts
- `mortgage_performance_snapshots.csv` - 36,000 mortgage performance records

## Architecture

This implementation follows the Retail Lending MCP Architecture design document:
- Each server focuses on a specific dataset/domain
- Tools provide consistent interfaces for data access
- Supports both individual lookups and aggregate analytics
- Time-series data available with flexible date filtering
- Ready for LLM orchestration and automated analysis

## Next Steps

1. **Add more tools** - Implement remaining tools from the design document (cohort management, cross-product aggregation, driver decomposition)
2. **Create client** - Build an MCP client that can call these servers
3. **LLM orchestration** - Integrate with an LLM agent to enable automated analysis workflows
4. **Advanced analytics** - Add plotting, vintage analysis, and decomposition capabilities
