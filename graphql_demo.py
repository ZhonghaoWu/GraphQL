"""
Demonstration script for querying GraphQL APIs and visualizing results.

Supported endpoints:
- Countries GraphQL API: basic metadata about countries and continents.
- Bitquery GraphQL API: sample Ethereum transfer data (requires API key; falls back to sample data if unavailable).

Use the --offline flag to skip network requests and rely on bundled sample responses.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
import pandas as pd
import requests

matplotlib.use("Agg")
import matplotlib.pyplot as plt


COUNTRIES_ENDPOINT = "https://countries.trevorblades.com/"
BITQUERY_ENDPOINT = "https://graphql.bitquery.io/"

COUNTRIES_QUERY = """
query CountriesByContinent {
  continents {
    code
    name
    countries {
      name
      capital
      currency
      languages {
        name
      }
    }
  }
}
"""

BITQUERY_ETH_TRANSFERS_QUERY = """
query EthereumTransfers($network: EthereumNetwork!, $from: ISO8601DateTime!, $till: ISO8601DateTime!) {
  ethereum(network: $network) {
    transfers(date: {since: $from, till: $till}) {
      date: date {date}
      count: countBigInt
    }
  }
}
"""

SAMPLE_COUNTRIES_RESPONSE: Dict[str, Any] = {
    "data": {
        "continents": [
            {
                "code": "AF",
                "name": "Africa",
                "countries": [
                    {"name": "Nigeria", "capital": "Abuja", "currency": "NGN", "languages": [{"name": "English"}]},
                    {"name": "Kenya", "capital": "Nairobi", "currency": "KES", "languages": [{"name": "English"}, {"name": "Swahili"}]},
                ],
            },
            {
                "code": "EU",
                "name": "Europe",
                "countries": [
                    {"name": "France", "capital": "Paris", "currency": "EUR", "languages": [{"name": "French"}]},
                    {"name": "Germany", "capital": "Berlin", "currency": "EUR", "languages": [{"name": "German"}]},
                    {"name": "Spain", "capital": "Madrid", "currency": "EUR", "languages": [{"name": "Spanish"}]},
                ],
            },
            {
                "code": "NA",
                "name": "North America",
                "countries": [
                    {"name": "Canada", "capital": "Ottawa", "currency": "CAD", "languages": [{"name": "English"}, {"name": "French"}]},
                    {"name": "United States", "capital": "Washington, D.C.", "currency": "USD", "languages": [{"name": "English"}]},
                ],
            },
        ]
    }
}

SAMPLE_BITQUERY_RESPONSE: Dict[str, Any] = {
    "data": {
        "ethereum": {
            "transfers": [
                {"date": {"date": "2024-05-20"}, "count": 10342},
                {"date": {"date": "2024-05-21"}, "count": 9876},
                {"date": {"date": "2024-05-22"}, "count": 11011},
                {"date": {"date": "2024-05-23"}, "count": 10123},
                {"date": {"date": "2024-05-24"}, "count": 11289},
            ]
        }
    }
}


class GraphQLClient:
    def __init__(self, endpoint: str, headers: Optional[Dict[str, str]] = None) -> None:
        self.endpoint = endpoint
        self.headers = headers or {}

    def execute(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = {"query": query, "variables": variables or {}}
        response = requests.post(self.endpoint, json=payload, headers=self.headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        if "errors" in data:
            raise RuntimeError(f"GraphQL returned errors: {data['errors']}")
        return data


def fetch_countries_data(client: GraphQLClient) -> Dict[str, Any]:
    return client.execute(COUNTRIES_QUERY)


def fetch_bitquery_eth_transfers(client: GraphQLClient, days_back: int = 5) -> Dict[str, Any]:
    from datetime import datetime, timedelta

    today = datetime.utcnow().date()
    start_date = today - timedelta(days=days_back)
    variables = {
        "network": "eth",
        "from": f"{start_date}T00:00:00Z",
        "till": f"{today}T00:00:00Z",
    }
    return client.execute(BITQUERY_ETH_TRANSFERS_QUERY, variables=variables)


def visualize_countries(data: Dict[str, Any], output_dir: Path) -> Path:
    continents = data.get("data", {}).get("continents", [])
    summary_rows: List[Dict[str, Any]] = []
    for continent in continents:
        summary_rows.append({
            "continent": continent.get("name"),
            "countries": len(continent.get("countries", [])),
        })

    df = pd.DataFrame(summary_rows).sort_values("countries", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(df["continent"], df["countries"], color="#4e79a7")
    ax.set_xlabel("Continent")
    ax.set_ylabel("Number of countries")
    ax.set_title("Countries per continent (GraphQL demo)")
    plt.xticks(rotation=45, ha="right")
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "countries_per_continent.png"
    fig.tight_layout()
    fig.savefig(path)
    return path


def visualize_transfers(data: Dict[str, Any], output_dir: Path) -> Path:
    transfers = data.get("data", {}).get("ethereum", {}).get("transfers", [])
    rows = [
        {"date": entry["date"]["date"], "transfers": int(entry["count"])} for entry in transfers
    ]
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(df["date"], df["transfers"], marker="o", color="#f28e2b")
    ax.set_xlabel("Date")
    ax.set_ylabel("Transfers")
    ax.set_title("Sample Ethereum transfers (GraphQL demo)")
    plt.xticks(rotation=45, ha="right")
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "bitquery_eth_transfers.png"
    fig.tight_layout()
    fig.savefig(path)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="GraphQL API demo with visualizations")
    parser.add_argument("--offline", action="store_true", help="Use bundled sample data instead of live queries")
    parser.add_argument("--bitquery-api-key", help="API key for Bitquery (required for live Bitquery queries)")
    parser.add_argument("--output", default="artifacts", help="Directory for generated plots")
    args = parser.parse_args()

    output_dir = Path(args.output)

    # Countries GraphQL
    if args.offline:
        countries_data = SAMPLE_COUNTRIES_RESPONSE
    else:
        countries_client = GraphQLClient(COUNTRIES_ENDPOINT)
        countries_data = fetch_countries_data(countries_client)
    countries_plot = visualize_countries(countries_data, output_dir)

    # Bitquery GraphQL
    if args.offline or not args.bitquery_api_key:
        bitquery_data = SAMPLE_BITQUERY_RESPONSE
    else:
        headers = {"X-API-KEY": args.bitquery_api_key}
        bitquery_client = GraphQLClient(BITQUERY_ENDPOINT, headers=headers)
        bitquery_data = fetch_bitquery_eth_transfers(bitquery_client)
    transfers_plot = visualize_transfers(bitquery_data, output_dir)

    summary = {
        "countries_plot": str(countries_plot),
        "transfers_plot": str(transfers_plot),
        "countries_query": COUNTRIES_QUERY,
        "bitquery_query": BITQUERY_ETH_TRANSFERS_QUERY,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
