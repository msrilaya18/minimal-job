# Minimal MLOps Job

This is a minimal MLOps-style batch job that reads OHLCV data, computes a rolling mean on the `close` column, generates a binary signal, and outputs metrics in JSON format.

## Local Run

To run the job locally:

1. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the script:
   ```bash
   python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
   ```

## Docker

To build and run using Docker:

1. Build the image:
   ```bash
   docker build -t mlops-task .
   ```
2. Run the container:
   ```bash
   docker run --rm mlops-task
   ```

## Example metrics.json Output

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4990,
  "latency_ms": 127,
  "seed": 42,
  "status": "success"
}
```
