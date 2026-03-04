#!/usr/bin/env python3
"""
Export Datasource Items to CSV

This script demonstrates how to export all items (signals, conditions, assets, etc.)
from a Seeq datasource to a CSV file using the REST API.

Usage:
    python example_datasource_export.py "Datasource Name" output.csv
    python example_datasource_export.py "Datasource Name" output.csv --include-archived
    python example_datasource_export.py "Datasource Name" output.csv --config custom_config.yaml

Example:
    python example_datasource_export.py "OSIsoft PI" pi_items.csv
"""

import argparse
import csv
import sys
from datetime import datetime
from seeq_rest_client import create_authenticated_client, load_config


def export_datasource_items(
    datasource_name: str,
    output_file: str,
    include_archived: bool = False,
    config_file: str = "config.yaml"
):
    """
    Export all items from a datasource to CSV.

    Args:
        datasource_name: Exact name of the datasource
        output_file: Path to output CSV file
        include_archived: Whether to include archived items
        config_file: Path to configuration file
    """
    print(f"Loading configuration from {config_file}...")
    config = load_config(config_file)

    print("Authenticating with Seeq...")
    client = create_authenticated_client(config)

    try:
        print(f"Searching for datasource '{datasource_name}'...")
        datasource = client.find_datasource_by_name(datasource_name)

        if not datasource:
            print(f"Error: Datasource '{datasource_name}' not found", file=sys.stderr)
            sys.exit(1)

        datasource_id = datasource['id']
        print(f"Found datasource: {datasource['name']} (ID: {datasource_id})")

        print(f"Retrieving items from datasource...")
        print(f"Include archived: {include_archived}")

        start_time = datetime.now()

        # Progress callback to show retrieval progress
        def progress_callback(count):
            print(f"  Retrieved {count} items...", end='\r')

        items = client.get_datasource_items(
            datasource_id=datasource_id,
            include_archived=include_archived,
            progress_callback=progress_callback
        )

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        print(f"\nRetrieved {len(items)} items in {duration:.2f} seconds")

        if not items:
            print("Warning: No items found in datasource", file=sys.stderr)
            return

        # Export to CSV
        print(f"Exporting to {output_file}...")

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            # Write metadata header
            f.write(f"# Datasource: {datasource['name']}\n")
            f.write(f"# Datasource ID: {datasource_id}\n")
            f.write(f"# Include Archived: {include_archived}\n")
            f.write(f"# Total Items: {len(items)}\n")
            f.write(f"# Export Date: {datetime.now().isoformat()}\n")
            f.write(f"# Duration: {duration:.2f} seconds\n")
            f.write("#\n")

            # Write CSV data
            fieldnames = ['name', 'type', 'dataId', 'seeqId', 'archived']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for item in items:
                row = {
                    'name': item.get('name', ''),
                    'type': item.get('type', ''),
                    'dataId': item.get('dataId', ''),
                    'seeqId': item.get('id', ''),
                    'archived': str(item.get('isArchived', False)).lower()
                }
                writer.writerow(row)

        print(f"Successfully exported {len(items)} items to {output_file}")

        # Print summary statistics
        type_counts = {}
        archived_count = 0

        for item in items:
            item_type = item.get('type', 'Unknown')
            type_counts[item_type] = type_counts.get(item_type, 0) + 1

            if item.get('isArchived', False):
                archived_count += 1

        print("\nSummary:")
        print(f"  Total items: {len(items)}")
        print(f"  Archived items: {archived_count}")
        print("\nItems by type:")
        for item_type, count in sorted(type_counts.items()):
            print(f"  {item_type}: {count}")

    finally:
        # Always logout to release session resources
        print("\nLogging out...")
        client.logout()


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Export all items from a Seeq datasource to CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Export all active items from a datasource:
    python example_datasource_export.py "OSIsoft PI" output.csv

  Include archived items in export:
    python example_datasource_export.py "OSIsoft PI" output.csv --include-archived

  Use custom config file:
    python example_datasource_export.py "OSIsoft PI" output.csv --config prod_config.yaml

Output CSV format:
  name,type,dataId,seeqId,archived
  Temperature_Sensor_1,Signal,TAG001,ITEM-123,false
  Pressure_Alarm,Condition,CALC001,ITEM-456,false
  Unit_1,Asset,ASSET001,ITEM-789,false

The CSV file includes a metadata header with export details.
        """
    )

    parser.add_argument(
        'datasource_name',
        help='Exact name of the datasource to export'
    )

    parser.add_argument(
        'output_file',
        help='Path to output CSV file'
    )

    parser.add_argument(
        '--include-archived',
        action='store_true',
        help='Include archived items in export (default: active only)'
    )

    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    args = parser.parse_args()

    try:
        export_datasource_items(
            datasource_name=args.datasource_name,
            output_file=args.output_file,
            include_archived=args.include_archived,
            config_file=args.config
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
