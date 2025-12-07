import pyarrow.parquet as pq
import pandas as pd

card = pq.read_table('data/card_performance_snapshots.parquet').to_pandas()
mort = pq.read_table('data/mortgage_performance_snapshots.parquet').to_pandas()

print('CARDS:')
print(f'  Unique accounts: {card["account_id"].nunique():,}')
print(f'  Snapshots: {len(card):,}')
print(f'  Date range: {card["snapshot_date"].min()} to {card["snapshot_date"].max()}')
print(f'  Avg snapshots per account: {len(card) / card["account_id"].nunique():.1f}')

print('\nMORTGAGES:')
print(f'  Unique accounts: {mort["account_id"].nunique():,}')
print(f'  Snapshots: {len(mort):,}')
print(f'  Date range: {mort["snapshot_date"].min()} to {mort["snapshot_date"].max()}')
print(f'  Avg snapshots per account: {len(mort) / mort["account_id"].nunique():.1f}')
