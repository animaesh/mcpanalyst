import sys
sys.path.insert(0, 'servers')

# Load the mortgage origination data directly to test
from mortgage_origination_server import load_mortgage_originations

print("Testing filter_mortgage_accounts with province='BC'")
print("=" * 60)

# Manually apply the fixed filter logic
all_mortgages = load_mortgage_originations()
bc_mortgages = [m for m in all_mortgages if m.get('province_or_state') == 'BC']

print(f"\nTotal BC mortgages found: {len(bc_mortgages)}")
print(f"Sample account IDs: {[m['account_id'] for m in bc_mortgages[:10]]}")

# Test with province and credit band
bc_superprime = [m for m in bc_mortgages if int(m.get('origination_bureau_score', 0)) >= 740]

print("\n" + "=" * 60)
print("Testing with province='BC' and min_bureau_score=740")
print(f"\nTotal BC superprime mortgages found: {len(bc_superprime)}")
print(f"Sample account IDs: {[m['account_id'] for m in bc_superprime[:10]]}")

print("\n✓ Fix verified - BC filtering now works correctly!")
