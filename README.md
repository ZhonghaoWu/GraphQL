# GraphQL

Research and test using GraphQL endpoints (e.g., Bitquery for blockchain data or other financial GraphQL APIs). Create a few sample queries and integrate them into a small Python script for visualizing queried data.

## Contents
- `graphql_demo.py`: Python script with sample GraphQL queries for the Countries API and Bitquery. Supports offline mode with bundled sample responses and generates basic matplotlib visualizations.
- `requirements.txt`: Python dependencies for running the demo.

## Running the demo
1. Install dependencies (ideally in a virtual environment):
   ```bash
   pip install -r requirements.txt
   ```
2. Run offline to use the bundled sample responses and generate plots:
   ```bash
   python graphql_demo.py --offline
   ```
   Generated charts are saved in the `artifacts/` directory.
3. For live Bitquery requests, supply your API key (and optionally omit `--offline` to query the Countries API live):
   ```bash
   python graphql_demo.py --bitquery-api-key YOUR_BITQUERY_API_KEY
   ```
   The script prints the plotted file paths and the GraphQL query text for quick reference.
