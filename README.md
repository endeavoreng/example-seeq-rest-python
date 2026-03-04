# Seeq REST API Python Examples

Standalone Python examples for working with the Seeq REST API without requiring the Seeq SDK or SPy modules. Perfect for integrating Seeq with custom applications, ETL pipelines, or automation scripts.

## Features

- **Simple Authentication** - Username/password or access key authentication
- **Data Export** - Export signal samples and condition capsules to CSV
- **Datasource Inventory** - List and export all items from a datasource
- **Pagination Handling** - Automatic pagination for large datasets
- **Minimal Dependencies** - Uses only `requests` and `PyYAML`
- **Language Agnostic** - REST API patterns applicable to any programming language

Perfect for data scientists, engineers, and developers who need to integrate Seeq data into custom workflows, analytics pipelines, or external systems.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure credentials
cp config_example.yaml config.yaml
# Edit config.yaml with your Seeq server URL and credentials

# 3. Export datasource items
python example_datasource_export.py "My Datasource" output.csv

# 4. Export signal data with resampling
python example_data_export.py "SIGNAL-ID" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --period 5min
```

## Files

- `seeq_rest_client.py` - Core REST API client with authentication and utility methods
- `example_datasource_export.py` - Export all items from a datasource by name
- `example_data_export.py` - Export signal samples or condition capsules with time range
- `config_example.yaml` - Configuration template (copy to `config.yaml` and fill in)
- `requirements.txt` - Python dependencies

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create configuration file:
```bash
cp config_example.yaml config.yaml
```

3. Edit `config.yaml` with your Seeq credentials:

**Option A: Username/Password**
```yaml
seeq:
  url: "https://your-seeq-server.com"
  username: "your-username"
  password: "your-password"
```

**Option B: Access Key** (recommended for automation)
```yaml
seeq:
  url: "https://your-seeq-server.com"
  auth_token: "your-access-key"
  auth_token_secret: "your-access-key-secret"
```

**Note:** Access keys use the same login flow as username/password - they're just longer-lived credentials. The access key goes in place of username, and the secret goes in place of password. Generate access keys from your Seeq user profile.

## Usage Examples

### Export Datasource Items

Export all items (signals, assets, conditions, etc.) from a datasource:

```bash
python example_datasource_export.py "My Datasource" output.csv
```

Options:
- `--include-archived` - Include archived items in export
- `--config CONFIG_FILE` - Use custom config file (default: config.yaml)

Output CSV columns:
- name
- type (Signal, Condition, Asset, etc.)
- dataId
- seeqId
- archived (true/false)

### Export Signal or Condition Data

Export signal samples or condition capsules for a time range:

```bash
# Export signal samples (with resampling)
python example_data_export.py "ITEM-ID" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv --period 5min

# Export condition capsules
python example_data_export.py "CONDITION-ID" "2024-01-01T00:00:00Z" "2024-01-02T00:00:00Z" output.csv
```

Options:
- `--period PERIOD` - Resample period for signals (e.g., 1min, 5min, 1h, 1d)
- `--config CONFIG_FILE` - Use custom config file (default: config.yaml)

Signal output CSV columns:
- time (ISO 8601)
- value

Condition output CSV columns:
- startTime (ISO 8601)
- endTime (ISO 8601)
- property columns (dynamic based on capsule properties)

## How It Works

### Authentication

The Seeq REST API uses session-based authentication:

1. **Login**: POST credentials (username/password OR access key/secret) to `/api/auth/login`
2. **Session Tokens**: Receive `sessionToken` and `csrfToken` in response **headers**:
   - `x-sq-auth: {sessionToken}`
   - `x-sq-csrf: {csrfToken}`
3. **Authenticated Requests**: Include tokens in all subsequent requests
4. **Logout**: DELETE to `/api/auth/login` to invalidate session (best practice)

**Important Notes:**
- Access keys authenticate the same way as username/password - both use `/api/auth/login`
- Session tokens are returned in response **headers**, not the response body
- Always call logout when done to release server resources
- All requests must include these headers:
  - `Content-Type: application/vnd.seeq.v1+json`
  - `Accept: application/vnd.seeq.v1+json`

### Datasource Items Export

1. Search for datasource by name: `GET /api/datasources`
2. Get items from datasource: `GET /api/items?datasourceId={id}`
3. Handle pagination using offset/limit
4. Export to CSV with metadata header

### Signal/Condition Data Export

The export tool automatically detects the item type and uses the appropriate API endpoint.

**For Signals** (Signal, StoredSignal, CalculatedSignal, etc.):
1. Get item details: `GET /api/items/{id}`
2. Detect item type contains "Signal"
3. Get samples: `GET /api/signals/{id}/samples?start={start}&end={end}&period={period}`
4. Handle pagination using continuation tokens
5. Export time/value pairs to CSV

**For Conditions** (Condition, CalculatedCondition, etc.):
1. Get item details: `GET /api/items/{id}`
2. Detect item type contains "Condition"
3. Get capsules: `GET /api/conditions/{id}/capsules?start={start}&end={end}`
4. Handle pagination using offset/limit
5. Export capsule start/end times and properties to CSV

**Note:** Type detection is case-insensitive and matches partial strings, so it works with all signal and condition variants (StoredSignal, CalculatedSignal, CalculatedCondition, etc.).

## API Endpoints Used

- `POST /api/auth/login` - Authentication (username/password or access key)
- `DELETE /api/auth/login` - Logout and invalidate session
- `GET /api/system/ping` - Server connectivity check
- `GET /api/datasources` - List datasources
- `GET /api/items` - Search/list items
- `GET /api/items/{id}` - Get item details
- `GET /api/signals/{id}/samples` - Get signal samples
- `GET /api/conditions/{id}/capsules` - Get condition capsules

## Key Concepts

### Time Formats

All timestamps use ISO 8601 format:
- `2024-01-01T00:00:00Z` (UTC)
- `2024-01-01T00:00:00-05:00` (with timezone offset)

### Pagination

**Offset-based** (datasources, items, condition capsules):
```python
params = {
    'offset': 0,
    'limit': 1000
}
# Continue until response has fewer items than limit
```

**Continuation token** (signal samples):
```python
# First request
response = get_samples(signal_id, start, end)
continuation = response.get('continuation')

# Subsequent requests
while continuation:
    response = get_samples(signal_id, start, end, continuation=continuation)
    continuation = response.get('continuation')
```

### Signal Resampling

Use the `period` parameter to resample signals:
- `1s`, `5s`, `30s` - Seconds
- `1min`, `5min`, `15min` - Minutes
- `1h`, `4h`, `12h` - Hours
- `1d`, `7d` - Days

Without `period`, returns raw samples at native frequency.

## Error Handling

All examples include error handling for:
- Authentication failures
- Network errors
- Item not found
- Invalid time ranges
- API rate limits

Check HTTP status codes:
- `200` - Success
- `401` - Unauthorized (invalid credentials or expired token)
- `404` - Not found
- `429` - Too many requests (rate limit)
- `500` - Server error

## Integration Notes

This code can be adapted for:
- Other programming languages (same REST endpoints)
- Scheduled data exports (cron jobs, task scheduler)
- ETL pipelines (extract data from Seeq)
- Custom dashboards and reports
- Data archival and backup

The REST API is language-agnostic - use the same endpoints from Java, C#, JavaScript, etc.

## Additional Resources

- **Seeq REST API Documentation**: Access the Swagger UI at `https://your-seeq-server.com/api-docs/` (replace with your server URL)
- **Seeq Developer Resources**: [Seeq Knowledge Base](https://support.seeq.com/)
- **Community Support**: [Seeq Community Forum](https://community.seeq.com/)

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## License

See [LICENSE](LICENSE) file for details.

## Keywords

Seeq, REST API, Python, data export, time series, industrial analytics, process data, signal processing, condition monitoring, data integration, ETL, automation
