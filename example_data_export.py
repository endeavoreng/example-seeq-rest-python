#!/usr/bin/env python3
"""
Export Signal or Condition Data to CSV

This script demonstrates how to export signal samples or condition capsules
from Seeq for a specific time range using the REST API.

Usage:
    # Export signal samples (raw)
    python example_data_export.py SIGNAL-ID "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv

    # Export signal samples with resampling
    python example_data_export.py SIGNAL-ID "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --period 5min

    # Export condition capsules
    python example_data_export.py CONDITION-ID "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv

    # Use custom config file
    python example_data_export.py ITEM-ID "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --config custom.yaml

Example:
    python example_data_export.py "12AB34CD-5678-90EF-GHIJ-KLMNOPQRSTUV" \\
        "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" temperature.csv --period 1min
"""

import argparse
import csv
import sys
from datetime import datetime
from seeq_rest_client import create_authenticated_client, load_config


def export_signal_data(
    client,
    signal_id: str,
    signal_name: str,
    start: str,
    end: str,
    output_file: str,
    period: str = None
):
    """
    Export signal samples to CSV.

    Args:
        client: Authenticated SeeqRestClient
        signal_id: Signal item ID
        signal_name: Signal name (for metadata)
        start: Start time (ISO 8601)
        end: End time (ISO 8601)
        output_file: Output CSV file path
        period: Optional resampling period (e.g., "1min", "5min", "1h")
    """
    print(f"Retrieving signal samples...")
    print(f"  Signal: {signal_name}")
    print(f"  Time range: {start} to {end}")
    if period:
        print(f"  Resampling period: {period}")

    start_time = datetime.now()

    def progress_callback(count):
        print(f"  Retrieved {count} samples...", end='\r')

    samples = client.get_all_signal_samples(
        signal_id=signal_id,
        start=start,
        end=end,
        period=period,
        progress_callback=progress_callback
    )

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\nRetrieved {len(samples)} samples in {duration:.2f} seconds")

    if not samples:
        print("Warning: No samples found in time range", file=sys.stderr)
        return

    # Export to CSV
    print(f"Exporting to {output_file}...")

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        # Write metadata header
        f.write(f"# Item Type: Signal\n")
        f.write(f"# Item Name: {signal_name}\n")
        f.write(f"# Item ID: {signal_id}\n")
        f.write(f"# Start Time: {start}\n")
        f.write(f"# End Time: {end}\n")
        if period:
            f.write(f"# Resampling Period: {period}\n")
        f.write(f"# Total Samples: {len(samples)}\n")
        f.write(f"# Export Date: {datetime.now().isoformat()}\n")
        f.write(f"# Duration: {duration:.2f} seconds\n")
        f.write("#\n")

        # Write CSV data
        fieldnames = ['time', 'value']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for sample in samples:
            row = {
                'time': sample.get('key', ''),
                'value': sample.get('value', '')
            }
            writer.writerow(row)

    print(f"Successfully exported {len(samples)} samples to {output_file}")


def export_condition_data(
    client,
    condition_id: str,
    condition_name: str,
    start: str,
    end: str,
    output_file: str
):
    """
    Export condition capsules to CSV.

    Args:
        client: Authenticated SeeqRestClient
        condition_id: Condition item ID
        condition_name: Condition name (for metadata)
        start: Start time (ISO 8601)
        end: End time (ISO 8601)
        output_file: Output CSV file path
    """
    print(f"Retrieving condition capsules...")
    print(f"  Condition: {condition_name}")
    print(f"  Time range: {start} to {end}")

    start_time = datetime.now()

    def progress_callback(count):
        print(f"  Retrieved {count} capsules...", end='\r')

    capsules = client.get_all_condition_capsules(
        condition_id=condition_id,
        start=start,
        end=end,
        progress_callback=progress_callback
    )

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\nRetrieved {len(capsules)} capsules in {duration:.2f} seconds")

    if not capsules:
        print("Warning: No capsules found in time range", file=sys.stderr)
        return

    # Collect all unique property names across all capsules
    all_properties = set()
    for capsule in capsules:
        props = capsule.get('properties', {})
        # Handle both dict and list formats
        if isinstance(props, dict):
            all_properties.update(props.keys())
        elif isinstance(props, list):
            for prop in props:
                if isinstance(prop, dict) and 'name' in prop:
                    all_properties.add(prop['name'])

    # Sort property names for consistent column ordering
    property_names = sorted(all_properties)

    # Export to CSV
    print(f"Exporting to {output_file}...")

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        # Write metadata header
        f.write(f"# Item Type: Condition\n")
        f.write(f"# Item Name: {condition_name}\n")
        f.write(f"# Item ID: {condition_id}\n")
        f.write(f"# Start Time: {start}\n")
        f.write(f"# End Time: {end}\n")
        f.write(f"# Total Capsules: {len(capsules)}\n")
        f.write(f"# Export Date: {datetime.now().isoformat()}\n")
        f.write(f"# Duration: {duration:.2f} seconds\n")
        f.write("#\n")

        # Write CSV data
        fieldnames = ['startTime', 'endTime'] + property_names
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for capsule in capsules:
            row = {
                'startTime': capsule.get('start', ''),
                'endTime': capsule.get('end', '')
            }

            # Add property values
            props = capsule.get('properties', {})
            if isinstance(props, dict):
                # Dictionary format
                for prop_name in property_names:
                    row[prop_name] = props.get(prop_name, '')
            elif isinstance(props, list):
                # List format: [{name, value, unitOfMeasure}, ...]
                props_dict = {}
                for prop in props:
                    if isinstance(prop, dict) and 'name' in prop:
                        value = prop.get('value', '')
                        uom = prop.get('unitOfMeasure', '')
                        # Include unit if present
                        if uom:
                            props_dict[prop['name']] = f"{value} {uom}"
                        else:
                            props_dict[prop['name']] = str(value)
                for prop_name in property_names:
                    row[prop_name] = props_dict.get(prop_name, '')

            writer.writerow(row)

    print(f"Successfully exported {len(capsules)} capsules to {output_file}")

    # Print summary
    print(f"\nCapsule properties ({len(property_names)}):")
    for prop_name in property_names:
        print(f"  - {prop_name}")


def export_item_data(
    item_id: str,
    start: str,
    end: str,
    output_file: str,
    period: str = None,
    config_file: str = "config.yaml"
):
    """
    Export signal or condition data to CSV (auto-detects item type).

    Args:
        item_id: Seeq item ID (signal or condition)
        start: Start time (ISO 8601 format)
        end: End time (ISO 8601 format)
        output_file: Path to output CSV file
        period: Optional resampling period for signals
        config_file: Path to configuration file
    """
    print(f"Loading configuration from {config_file}...")
    config = load_config(config_file)

    print("Authenticating with Seeq...")
    client = create_authenticated_client(config)

    try:
        print(f"Retrieving item details for ID: {item_id}...")
        item = client.get_item(item_id)

        item_type = item.get('type', '')
        item_name = item.get('name', 'Unknown')

        print(f"Item type: {item_type}")
        print(f"Item name: {item_name}")

        # Check if type contains 'Signal' or 'Condition' (case-insensitive)
        # This handles variants like 'StoredSignal', 'CalculatedSignal', etc.
        item_type_lower = item_type.lower()

        if 'signal' in item_type_lower:
            export_signal_data(
                client, item_id, item_name, start, end, output_file, period
            )
        elif 'condition' in item_type_lower:
            if period:
                print("Warning: --period parameter is ignored for conditions", file=sys.stderr)
            export_condition_data(
                client, item_id, item_name, start, end, output_file
            )
        else:
            print(f"Error: Unsupported item type '{item_type}'", file=sys.stderr)
            print("Supported types: Items containing 'Signal' or 'Condition' in the type", file=sys.stderr)
            sys.exit(1)

    finally:
        # Always logout to release session resources
        print("\nLogging out...")
        client.logout()


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Export signal samples or condition capsules from Seeq to CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Export signal samples (raw frequency):
    python example_data_export.py "ITEM-123" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv

  Export signal samples with 5-minute resampling:
    python example_data_export.py "ITEM-123" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --period 5min

  Export condition capsules:
    python example_data_export.py "CONDITION-456" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv

  Use custom config file:
    python example_data_export.py "ITEM-123" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --config prod.yaml

Time Format:
  Use ISO 8601 format with timezone:
    - UTC: "2024-01-01T00:00:00Z"
    - With offset: "2024-01-01T00:00:00-05:00"

Resampling Periods (signals only):
  - Seconds: 1s, 5s, 30s
  - Minutes: 1min, 5min, 15min, 30min
  - Hours: 1h, 4h, 12h
  - Days: 1d, 7d

Signal Output CSV:
  time,value
  2024-01-01T00:00:00Z,72.5
  2024-01-01T00:05:00Z,73.2

Condition Output CSV:
  startTime,endTime,Property1,Property2
  2024-01-01T08:00:00Z,2024-01-01T16:00:00Z,Value1,Value2
  2024-01-01T16:00:00Z,2024-01-02T00:00:00Z,Value3,Value4
        """
    )

    parser.add_argument(
        'item_id',
        help='Seeq item ID (signal or condition)'
    )

    parser.add_argument(
        'start',
        help='Start time in ISO 8601 format (e.g., "2024-01-01T00:00:00Z")'
    )

    parser.add_argument(
        'end',
        help='End time in ISO 8601 format (e.g., "2024-01-02T00:00:00Z")'
    )

    parser.add_argument(
        'output_file',
        help='Path to output CSV file'
    )

    parser.add_argument(
        '--period',
        help='Resampling period for signals (e.g., "1min", "5min", "1h", "1d")'
    )

    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    args = parser.parse_args()

    try:
        export_item_data(
            item_id=args.item_id,
            start=args.start,
            end=args.end,
            output_file=args.output_file,
            period=args.period,
            config_file=args.config
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
