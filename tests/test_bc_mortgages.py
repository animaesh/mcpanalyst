import sys
sys.path.insert(0, 'servers')

from mortgage_origination_server import load_mortgage_originations

morts = load_mortgage_originations()
print(f"Total mortgages: {len(morts)}")

# Check for BC mortgages
bc_morts = [m for m in morts if 'province_or_state' in m and m['province_or_state'] == 'BC']
print(f"BC mortgages (by province_or_state field): {len(bc_morts)}")

if bc_morts:
    import json
    print("\nSample BC mortgage:")
    print(json.dumps(bc_morts[0], indent=2))

# Check what provinces exist
provinces = set(m.get('province_or_state') for m in morts if 'province_or_state' in m)
print(f"\nProvinces in mortgage data: {sorted(provinces)}")
