"""
Convert all CSV data files to Parquet format for better performance
"""

import csv
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

def csv_to_parquet(csv_file: Path, parquet_file: Path):
    """Convert a CSV file to Parquet format."""
    print(f"Converting {csv_file.name} to Parquet...")
    
    # Read CSV and infer schema
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    if not rows:
        print(f"  ⚠️  Skipping {csv_file.name} (empty file)")
        return
    
    # Convert to PyArrow table
    table = pa.Table.from_pylist(rows)
    
    # Write to Parquet with compression
    pq.write_table(table, parquet_file, compression='snappy')
    
    # Get file sizes
    csv_size = csv_file.stat().st_size
    parquet_size = parquet_file.stat().st_size
    reduction = ((csv_size - parquet_size) / csv_size * 100)
    
    print(f"  ✓ Created {parquet_file.name}")
    print(f"    CSV: {csv_size:,} bytes → Parquet: {parquet_size:,} bytes ({reduction:.1f}% reduction)")

def main():
    print("=" * 80)
    print("CSV to Parquet Conversion")
    print("=" * 80)
    print()
    
    # Find all CSV files
    csv_files = list(DATA_DIR.glob("*.csv"))
    
    print(f"Found {len(csv_files)} CSV files to convert\n")
    
    total_csv_size = 0
    total_parquet_size = 0
    
    for csv_file in csv_files:
        parquet_file = csv_file.with_suffix('.parquet')
        
        try:
            csv_to_parquet(csv_file, parquet_file)
            total_csv_size += csv_file.stat().st_size
            total_parquet_size += parquet_file.stat().st_size
        except Exception as e:
            print(f"  ❌ Error converting {csv_file.name}: {e}")
        
        print()
    
    print("=" * 80)
    print("Conversion Complete!")
    print("=" * 80)
    print(f"Total CSV size: {total_csv_size:,} bytes")
    print(f"Total Parquet size: {total_parquet_size:,} bytes")
    print(f"Overall reduction: {((total_csv_size - total_parquet_size) / total_csv_size * 100):.1f}%")
    print()
    print("Note: CSV files have been kept for backward compatibility.")
    print("All servers will now use Parquet files for better performance.")

if __name__ == "__main__":
    main()
