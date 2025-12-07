# MCP Performance Analytics Server

A comprehensive Model Context Protocol (MCP) server providing flexible performance analytics for credit card and mortgage portfolios.

## 🎯 Overview

This project implements a **unified performance analytics server** with 3 specialized tools that provide vintage analysis, calendar trends, and current performance snapshots for financial products. Built with DuckDB for fast SQL queries on Parquet files.

## ✨ Features

- **3 Specialized Tools**
  - `get_vintage_performance()` - MOB-based lifecycle analysis
  - `get_calendar_performance_trends()` - Calendar month trends
  - `get_current_cohort_snapshot()` - Latest performance dashboard

- **6 Comprehensive Metrics**
  - Write-off rate (per open accounts)
  - Delinquency rate (30+ DPD)
  - Average balance
  - Close rate (per open accounts)
  - Prepayment rate (mortgages only)
  - Credit utilization rate (cards only)

- **Flexible Analysis Dimensions**
  - Time: MOB vs Calendar month
  - Metric basis: Units vs Dollars
  - Cumulative: Period vs Cumulative
  - Comparison: Segment, Vintage quarter, or Both

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- `uv` package manager
- VS Code (optional, for development)

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd mcp-analyst

# Install dependencies (automatically handled by uv)
uv pip install fastmcp duckdb pandas pyarrow numpy
```

### Running Tests

```bash
# Run comprehensive test suite
cd "D:\October 2025\mcp\Code Examples\mcp-analyst"
uv run python tests\test_performance_analytics.py

# Run serialization validation test
uv run python tests\test_serialization.py
```

### Adding to Claude Desktop

Add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "performance-analytics": {
      "command": "uv",
      "args": [
        "--directory",
        "D:\\October 2025\\mcp\\Code Examples\\mcp-analyst",
        "run",
        "python",
        "servers/performance_analytics_server.py"
      ]
    }
  }
}
```

Then restart Claude Desktop.

## 📊 Usage Examples

### Example 1: Vintage Performance Analysis

```python
# Create cohort and analyze MOB-based writeoff rates
get_vintage_performance(
    cohort_id="cohort_cmp_20251207",
    product_type="card",
    metric="writeoff_rate_per_open",
    metric_basis="units",
    cumulative=True,
    comparison_dimension="segment"
)
```

### Example 2: Calendar Trends

```python
# Track delinquency rates across calendar months
get_calendar_performance_trends(
    cohort_id="cohort_cmp_20251207",
    product_type="card",
    metric="delinquency_rate",
    metric_basis="units",
    comparison_dimension="segment"
)
```

### Example 3: Current Dashboard

```python
# Get latest performance snapshot across all metrics
get_current_cohort_snapshot(
    cohort_id="cohort_cmp_20251207",
    product_type="card",
    comparison_dimension="segment"
)
```

## 🏗️ Architecture

### Unified Server Design

Single server handles both products (cards and mortgages) with no tool duplication:
- `product_type` parameter routes to correct data files
- Metric registry centralizes all definitions
- Dynamic SQL generation based on parameters

### DuckDB Optimization

- Direct Parquet file queries with on-the-fly JOINs
- No intermediate denormalized datasets required
- Sub-100ms query times for large cohorts
- Efficient window functions for cumulative metrics

### Folder Structure

```
mcp-analyst/
├── servers/
│   ├── performance_analytics_server.py  # Main analytics server
│   ├── client_cohort_server.py          # Cohort management
│   ├── card_origination_server.py
│   ├── mortgage_origination_server.py
│   └── ... (other servers)
├── tests/
│   ├── test_performance_analytics.py    # Comprehensive test suite
│   ├── test_serialization.py            # JSON serialization validation
│   └── ... (other tests)
├── docs/
│   ├── TEST_RESULTS_SUMMARY.md
│   ├── PERFORMANCE_TOOL_DESIGN.md
│   ├── SERIALIZATION_BUG_FIX.md
│   ├── QUICK_REFERENCE.md
│   └── ... (other documentation)
└── data/
    ├── card_performance_snapshots.parquet
    ├── mortgage_performance_snapshots.parquet
    └── ... (data files)
```

## 🧪 Test Coverage

**Success Rate:** 100% (8/8 tests passed)  
**Execution Time:** ~2 seconds

### Test Categories
- ✅ Metric Registry (6 metrics)
- ✅ Parameter Validation (12 combinations)
- ✅ Tool 1: Vintage Performance (Cards - 8 scenarios)
- ✅ Tool 1: Vintage Performance (Mortgages - 3 scenarios)
- ✅ Tool 2: Calendar Trends (Cards - 2 scenarios)
- ✅ Tool 2: Calendar Trends (Mortgages - 3 scenarios)
- ✅ Tool 3: Current Snapshot (Cards - 2 scenarios)
- ✅ Tool 3: Current Snapshot (Mortgages - 1 scenario)

## 📈 Performance Metrics

| Analysis Type | Query Time | Data Volume | Result |
|--------------|------------|-------------|---------|
| Vintage Performance (Cards) | 50-84ms | 48,000 snapshots | ✅ |
| Vintage Performance (Mortgages) | ~80ms | 3,924 snapshots | ✅ |
| Calendar Trends | 32-50ms | Monthly aggregation | ✅ |
| Current Snapshot | 72-109ms | Latest date multi-metric | ✅ |

**Average Query Time:** ~82ms

## 🛠️ Development

### Key Technologies

- **FastMCP** - MCP server framework
- **DuckDB** - High-performance SQL engine
- **Pandas** - Data manipulation
- **PyArrow** - Parquet file handling
- **NumPy** - Numerical operations

### Running the Development Server

```bash
cd "D:\October 2025\mcp\Code Examples\mcp-analyst\servers"
fastmcp dev performance_analytics_server.py
```

### Adding New Metrics

1. Add metric definition to `METRIC_DEFINITIONS` in `performance_analytics_server.py`
2. Specify calculation SQL for period/cumulative and units/dollars
3. Add product compatibility
4. Create test cases in `test_performance_analytics.py`

## 📚 Documentation

- **[Quick Reference](docs/QUICK_REFERENCE.md)** - Usage guide and examples
- **[Performance Tool Design](docs/PERFORMANCE_TOOL_DESIGN.md)** - Architecture and design decisions
- **[Test Results Summary](docs/TEST_RESULTS_SUMMARY.md)** - Comprehensive test documentation
- **[Serialization Bug Fix](docs/SERIALIZATION_BUG_FIX.md)** - JSON serialization solution
- **[DuckDB Optimization](docs/DUCKDB_OPTIMIZATION.md)** - Performance optimization details

## 🐛 Known Issues & Solutions

### JSON Serialization (Fixed ✅)
**Issue:** Numpy types causing serialization errors in Claude Desktop  
**Solution:** Explicit type conversion to native Python types throughout all tools  
**Status:** Fixed and validated with serialization tests

## 🤝 Contributing

This is a personal project for portfolio analytics. For questions or suggestions, please contact the repository owner.

## 📝 License

[Add your license here]

## 🙏 Acknowledgments

- Built with FastMCP framework
- DuckDB for high-performance analytics
- Model Context Protocol (MCP) specification

## 📞 Contact

[Add your contact information here]

---

**Status:** ✅ Production Ready  
**Last Updated:** December 7, 2025  
**Version:** 1.0.0
