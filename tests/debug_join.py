import duckdb

# Test 1: Check mortgages with province_or_state = BC
conn = duckdb.connect(':memory:')
result = conn.execute("SELECT COUNT(*) FROM read_parquet('data/mortgage_origination_drivers.parquet') WHERE province_or_state = 'BC'").fetchone()
print(f"BC mortgages (no join): {result[0]}")

# Test 2: Check with JOIN on clients
result2 = conn.execute("""
    SELECT COUNT(*) 
    FROM read_parquet('data/mortgage_origination_drivers.parquet') o
    INNER JOIN read_parquet('data/master_clients.parquet') c ON o.client_id = c.client_id
    WHERE c.province = 'BC'
""").fetchone()
print(f"BC mortgages (with JOIN on master_clients): {result2[0]}")

# Test 3: Check unique provinces in mortgages
result3 = conn.execute("SELECT DISTINCT province_or_state FROM read_parquet('data/mortgage_origination_drivers.parquet') LIMIT 5").fetchall()
print(f"Sample provinces in mortgages: {result3}")

# Test 4: Check if any client_ids match
result4 = conn.execute("""
    SELECT COUNT(DISTINCT o.client_id) 
    FROM read_parquet('data/mortgage_origination_drivers.parquet') o
    WHERE o.client_id IN (SELECT client_id FROM read_parquet('data/master_clients.parquet'))
""").fetchone()
print(f"Mortgage client_ids that exist in master_clients: {result4[0]}")

conn.close()
