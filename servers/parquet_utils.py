"""
Parquet file utilities for MCP servers
Provides helper functions for reading and writing Parquet files
"""

import pyarrow as pa
import pyarrow.parquet as pq
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional


def read_parquet_to_dict(file_path: Path, key_column: Optional[str] = None) -> Dict:
    """
    Read a Parquet file and return as dictionary.
    
    Args:
        file_path: Path to the Parquet file
        key_column: Optional column to use as dictionary keys
    
    Returns:
        Dictionary of rows (keyed by key_column if provided, otherwise list-like dict)
    """
    if not file_path.exists():
        return {}
    
    table = pq.read_table(file_path)
    df = table.to_pandas()
    
    if key_column and key_column in df.columns:
        return {row[key_column]: row.to_dict() for _, row in df.iterrows()}
    else:
        return {i: row.to_dict() for i, row in df.iterrows()}


def read_parquet_to_list(file_path: Path) -> List[Dict]:
    """
    Read a Parquet file and return as list of dictionaries.
    
    Args:
        file_path: Path to the Parquet file
    
    Returns:
        List of row dictionaries
    """
    if not file_path.exists():
        return []
    
    table = pq.read_table(file_path)
    df = table.to_pandas()
    return df.to_dict('records')


def write_parquet(file_path: Path, data: List[Dict], append: bool = False):
    """
    Write data to a Parquet file.
    
    Args:
        file_path: Path to the Parquet file
        data: List of dictionaries to write
        append: If True, append to existing file; if False, overwrite
    """
    if not data:
        return
    
    # Create new table from data
    new_df = pd.DataFrame(data)
    new_table = pa.Table.from_pandas(new_df)
    
    if append and file_path.exists():
        try:
            # Read existing data
            existing_table = pq.read_table(file_path)
            # Concatenate tables
            combined_table = pa.concat_tables([existing_table, new_table])
            # Write combined table
            pq.write_table(combined_table, file_path, compression='snappy')
        except Exception as e:
            # If reading fails (corrupt file), just overwrite
            print(f"Warning: Could not read existing file {file_path}, overwriting. Error: {e}")
            file_path.parent.mkdir(parents=True, exist_ok=True)
            pq.write_table(new_table, file_path, compression='snappy')
    else:
        # Write new file
        file_path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(new_table, file_path, compression='snappy')


def filter_parquet(file_path: Path, filters: Dict[str, Any]) -> List[Dict]:
    """
    Read and filter a Parquet file.
    
    Args:
        file_path: Path to the Parquet file
        filters: Dictionary of column:value pairs to filter on
    
    Returns:
        List of matching row dictionaries
    """
    if not file_path.exists():
        return []
    
    table = pq.read_table(file_path)
    df = table.to_pandas()
    
    # Apply filters
    for col, value in filters.items():
        if col in df.columns:
            df = df[df[col] == value]
    
    return df.to_dict('records')


def update_parquet(file_path: Path, key_column: str, key_value: Any, updates: Dict[str, Any]):
    """
    Update specific rows in a Parquet file.
    
    Args:
        file_path: Path to the Parquet file
        key_column: Column to use as key for matching rows
        key_value: Value to match in key_column
        updates: Dictionary of column:value pairs to update
    """
    if not file_path.exists():
        return
    
    table = pq.read_table(file_path)
    df = table.to_pandas()
    
    # Update matching rows
    mask = df[key_column] == key_value
    for col, value in updates.items():
        if col in df.columns:
            df.loc[mask, col] = value
    
    # Write back
    updated_table = pa.Table.from_pandas(df)
    pq.write_table(updated_table, file_path, compression='snappy')


def delete_from_parquet(file_path: Path, key_column: str, key_value: Any) -> int:
    """
    Delete rows from a Parquet file.
    
    Args:
        file_path: Path to the Parquet file
        key_column: Column to use as key for matching rows
        key_value: Value to match in key_column for deletion
    
    Returns:
        Number of rows deleted
    """
    if not file_path.exists():
        return 0
    
    table = pq.read_table(file_path)
    df = table.to_pandas()
    
    # Count rows to delete
    rows_before = len(df)
    
    # Remove matching rows
    df = df[df[key_column] != key_value]
    
    # Write back
    updated_table = pa.Table.from_pandas(df)
    pq.write_table(updated_table, file_path, compression='snappy')
    
    return rows_before - len(df)
