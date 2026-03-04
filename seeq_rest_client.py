"""
Seeq REST API Client - Standalone Implementation

This module provides a standalone Python client for the Seeq REST API,
without dependencies on the Seeq SDK or SPy modules.

Usage:
    from seeq_rest_client import SeeqRestClient

    client = SeeqRestClient("https://your-seeq-server.com")
    client.authenticate(username="user", password="pass")

    # Search for items
    results = client.search_items(name="Temperature")

    # Get datasource items
    items = client.get_datasource_items(datasource_id)

    # Export signal samples
    samples = client.get_signal_samples(signal_id, start, end)

    # Export condition capsules
    capsules = client.get_condition_capsules(condition_id, start, end)
"""

import requests
from typing import Dict, Any, List, Optional, Callable
from urllib.parse import urljoin


class SeeqRestClient:
    """
    Standalone REST API client for Seeq.

    Handles authentication, session management, and provides methods
    for common Seeq operations using direct HTTP requests.
    """

    def __init__(self, base_url: str):
        """
        Initialize the Seeq REST client.

        Args:
            base_url: Base URL of Seeq server (e.g., "https://seeq.example.com")
        """
        self.base_url = base_url.rstrip('/')
        self.api_url = f"{self.base_url}/api"
        self.session_token = None
        self.csrf_token = None

    def _get_headers(self, include_auth: bool = True) -> Dict[str, str]:
        """
        Get standard headers for Seeq API requests.

        Args:
            include_auth: Whether to include authentication tokens

        Returns:
            dict: HTTP headers
        """
        headers = {
            "Content-Type": "application/vnd.seeq.v1+json",
            "Accept": "application/vnd.seeq.v1+json"
        }

        if include_auth and self.session_token:
            headers["x-sq-auth"] = self.session_token
            if self.csrf_token:
                headers["x-sq-csrf"] = self.csrf_token

        return headers

    def authenticate(
        self,
        username: str,
        password: str,
        auth_provider_class: str = "Auth",
        auth_provider_id: str = "Seeq"
    ) -> Dict[str, Any]:
        """
        Authenticate with Seeq and obtain session tokens.

        Note: To use an access key, pass the access key as 'username' and
        the secret as 'password'. Seeq treats access keys the same as
        username/password for the login flow.

        Args:
            username: Seeq username or access key
            password: Seeq password or access key secret
            auth_provider_class: Authentication provider class (default: "Auth")
            auth_provider_id: Authentication provider ID (default: "Seeq")

        Returns:
            dict: Authentication response with user info

        Raises:
            requests.HTTPError: If authentication fails
        """
        url = f"{self.api_url}/auth/login"
        headers = self._get_headers(include_auth=False)

        data = {
            "username": username,
            "password": password,
            "authProviderClass": auth_provider_class,
            "authProviderId": auth_provider_id
        }

        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()

        result = response.json()

        # Store tokens for subsequent requests from response HEADERS
        self.session_token = response.headers.get('x-sq-auth')
        self.csrf_token = response.headers.get('x-sq-csrf')

        return result

    def logout(self) -> None:
        """
        Logout and invalidate the current session.

        Best practice: Always call logout when done with the session to
        release server resources and invalidate the session token.
        """
        if not self.session_token:
            return  # Nothing to logout from

        try:
            # Use DELETE method for logout
            url = f"{self.api_url}/auth/login"
            headers = self._get_headers()
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
        except requests.HTTPError:
            # If DELETE fails, session may already be invalid or endpoint may differ
            # This is not critical - we'll clear the tokens anyway
            pass
        finally:
            # Clear tokens regardless of logout success
            self.session_token = None
            self.csrf_token = None

    def ping(self, use_auth: bool = False) -> Dict[str, Any]:
        """
        Ping the Seeq server to check connectivity.

        Args:
            use_auth: Whether to include authentication (default: False)

        Returns:
            dict: Ping response
        """
        url = f"{self.api_url}/system/ping"
        headers = self._get_headers(include_auth=use_auth)

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        return response.json()

    def get_server_status(self) -> Dict[str, Any]:
        """
        Get Seeq server status and version information.

        Returns:
            dict: Server status details
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/system/server-status"
        headers = self._get_headers()

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        return response.json()

    def search_items(
        self,
        name: str = None,
        types: List[str] = None,
        datasource_id: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Search for items in Seeq.

        Args:
            name: Partial or full item name to search
            types: List of item types (e.g., ['Signal', 'Condition', 'Asset'])
            datasource_id: Filter by datasource ID
            limit: Maximum results per page (default: 100)
            offset: Pagination offset (default: 0)

        Returns:
            dict: Search results with 'items' list and pagination info
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/items"
        headers = self._get_headers()

        params = {
            "limit": limit,
            "offset": offset
        }

        if name:
            params['nameSearch'] = name

        if types:
            params['types'] = ','.join(types)

        if datasource_id:
            params['datasourceId'] = datasource_id

        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()

        return response.json()

    def get_item(self, item_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific item.

        Args:
            item_id: The Seeq item ID

        Returns:
            dict: Item details including name, type, properties, etc.
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/items/{item_id}"
        headers = self._get_headers()

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        return response.json()

    def find_datasource_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Find a datasource by exact name match.

        Args:
            name: Exact datasource name

        Returns:
            dict: Datasource details, or None if not found
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/datasources"
        headers = self._get_headers()

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        datasources = response.json().get('datasources', [])

        for ds in datasources:
            if ds.get('name') == name:
                return ds

        return None

    def get_datasource_items(
        self,
        datasource_id: str,
        limit: int = 1000,
        include_archived: bool = False,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all items from a datasource with automatic pagination.

        Args:
            datasource_id: The datasource ID
            limit: Items per page (default: 1000, max: 10000)
            include_archived: Whether to include archived items
            progress_callback: Optional callback function called with item count

        Returns:
            list: All items from the datasource
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        all_items = []
        offset = 0

        while True:
            params = {
                'datasourceId': datasource_id,
                'limit': limit,
                'offset': offset
            }

            # Only add isArchived filter if we want archived items
            # Omitting it returns active items by default
            if include_archived:
                params['isArchived'] = True

            url = f"{self.api_url}/items"
            headers = self._get_headers()

            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            result = response.json()
            items = result.get('items', [])

            all_items.extend(items)

            if progress_callback:
                progress_callback(len(all_items))

            # Check if we have fewer items than requested (primary check)
            # This is the most reliable way to detect end of pagination
            if len(items) < limit:
                break

            # Safety check: avoid infinite loops with max iterations
            if offset > 1000000:  # Sanity check - stop after 1M items
                break

            offset += limit

        return all_items

    def get_signal_samples(
        self,
        signal_id: str,
        start: str,
        end: str,
        period: Optional[str] = None,
        continuation: Optional[str] = None,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> Dict[str, Any]:
        """
        Get signal samples for a time range.

        Args:
            signal_id: The signal item ID
            start: Start time (ISO 8601 format, e.g., "2024-01-01T00:00:00Z")
            end: End time (ISO 8601 format)
            period: Optional resampling period (e.g., "1min", "5min", "1h")
            continuation: Continuation token for pagination
            progress_callback: Optional callback function called with sample count

        Returns:
            dict: Response with 'samples' list and optional 'continuation' token
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/signals/{signal_id}/samples"
        headers = self._get_headers()

        params = {
            'start': start,
            'end': end
        }

        if period:
            params['period'] = period

        if continuation:
            params['continuation'] = continuation

        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()

        result = response.json()

        if progress_callback:
            progress_callback(len(result.get('samples', [])))

        return result

    def get_all_signal_samples(
        self,
        signal_id: str,
        start: str,
        end: str,
        period: Optional[str] = None,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all signal samples for a time range with automatic pagination.

        Args:
            signal_id: The signal item ID
            start: Start time (ISO 8601 format)
            end: End time (ISO 8601 format)
            period: Optional resampling period (e.g., "1min", "5min", "1h")
            progress_callback: Optional callback function called with total sample count

        Returns:
            list: All samples from the signal
        """
        all_samples = []
        continuation = None

        while True:
            result = self.get_signal_samples(
                signal_id, start, end, period, continuation
            )

            samples = result.get('samples', [])
            all_samples.extend(samples)

            if progress_callback:
                progress_callback(len(all_samples))

            continuation = result.get('continuation')
            if not continuation:
                break

        return all_samples

    def get_condition_capsules(
        self,
        condition_id: str,
        start: str,
        end: str,
        limit: int = 1000,
        offset: int = 0,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> Dict[str, Any]:
        """
        Get condition capsules for a time range.

        Args:
            condition_id: The condition item ID
            start: Start time (ISO 8601 format)
            end: End time (ISO 8601 format)
            limit: Maximum capsules per page (default: 1000)
            offset: Pagination offset
            progress_callback: Optional callback function called with capsule count

        Returns:
            dict: Response with 'capsules' list and pagination info
        """
        if not self.session_token:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        url = f"{self.api_url}/conditions/{condition_id}/capsules"
        headers = self._get_headers()

        params = {
            'start': start,
            'end': end,
            'limit': limit,
            'offset': offset
        }

        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()

        result = response.json()

        if progress_callback:
            progress_callback(len(result.get('capsules', [])))

        return result

    def get_all_condition_capsules(
        self,
        condition_id: str,
        start: str,
        end: str,
        limit: int = 1000,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all condition capsules for a time range with automatic pagination.

        Args:
            condition_id: The condition item ID
            start: Start time (ISO 8601 format)
            end: End time (ISO 8601 format)
            limit: Capsules per page (default: 1000)
            progress_callback: Optional callback function called with total capsule count

        Returns:
            list: All capsules from the condition
        """
        all_capsules = []
        offset = 0

        while True:
            result = self.get_condition_capsules(
                condition_id, start, end, limit, offset
            )

            capsules = result.get('capsules', [])
            all_capsules.extend(capsules)

            if progress_callback:
                progress_callback(len(all_capsules))

            # Check if we've retrieved all capsules
            if len(capsules) < limit:
                break

            offset += limit

        return all_capsules


def load_config(config_file: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.

    Args:
        config_file: Path to config file (default: "config.yaml")

    Returns:
        dict: Configuration dictionary
    """
    import yaml

    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)

    return config


def create_authenticated_client(config: Dict[str, Any] = None) -> SeeqRestClient:
    """
    Create and authenticate a Seeq REST client from configuration.

    Args:
        config: Configuration dict (if None, loads from config.yaml)

    Returns:
        SeeqRestClient: Authenticated client instance
    """
    if config is None:
        config = load_config()

    seeq_config = config.get('seeq', {})

    url = seeq_config.get('url')
    if not url:
        raise ValueError("Missing 'seeq.url' in configuration")

    client = SeeqRestClient(url)

    # Authenticate using provided credentials
    # Note: auth_token can be used as username if using access key authentication
    username = seeq_config.get('auth_token') or seeq_config.get('username')
    password = seeq_config.get('auth_token_secret') or seeq_config.get('password')

    if not username or not password:
        raise ValueError("Missing authentication credentials in configuration. "
                        "Provide either username/password or auth_token/auth_token_secret")

    auth_params = {
        'username': username,
        'password': password
    }

    # Add optional auth provider settings
    if seeq_config.get('auth_provider_class'):
        auth_params['auth_provider_class'] = seeq_config['auth_provider_class']
    if seeq_config.get('auth_provider_id'):
        auth_params['auth_provider_id'] = seeq_config['auth_provider_id']

    try:
        auth_result = client.authenticate(**auth_params)
        # Verify authentication succeeded
        if not client.session_token:
            raise RuntimeError(f"Authentication failed - no session token received. Response: {auth_result}")
    except requests.HTTPError as e:
        error_msg = f"Authentication failed: {e}"
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_details = e.response.json()
                error_msg += f"\nDetails: {error_details}"
            except:
                error_msg += f"\nResponse: {e.response.text}"
        raise RuntimeError(error_msg) from e
    except Exception as e:
        # Catch any other errors during authentication
        raise RuntimeError(f"Unexpected error during authentication: {e}") from e

    return client
