import argparse
import logging
import yaml
import pandas as pd
import numpy as np
import time
import json
import sys
import os

def setup_logging(log_file):
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

def write_metrics(output_file, payload):
    with open(output_file, 'w') as f:
        json.dump(payload, f, indent=2)
    # Also print to stdout as per requirements
    print(json.dumps(payload, indent=2))

def main():
    start_time = time.time()
    
    parser = argparse.ArgumentParser(description="MLOps Batch Job")
    parser.add_argument('--input', required=True, help="Input CSV file")
    parser.add_argument('--config', required=True, help="YAML config file")
    parser.add_argument('--output', required=True, help="Output metrics JSON file")
    parser.add_argument('--log-file', required=True, dest='log_file', help="Log file path")
    args = parser.parse_args()

    # Step 0: Initial setups
    setup_logging(args.log_file)
    logging.info("Job start timestamp: %s", time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(start_time)))
    
    version = "unknown"
    
    try:
        # Step 1: Load + validate config
        if not os.path.exists(args.config):
            raise FileNotFoundError(f"Config file not found: {args.config}")
            
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
            
        if not isinstance(config, dict):
            raise ValueError("Invalid config structure: must be a dictionary")
            
        required_keys = ['seed', 'window', 'version']
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required config key: {key}")
                
        seed = config['seed']
        window = config['window']
        version = config['version']
        
        np.random.seed(seed)
        logging.info("Config loaded + validated (seed=%s, window=%s, version=%s)", seed, window, version)
        
        # Step 2: Load + validate dataset
        if not os.path.exists(args.input):
            raise FileNotFoundError(f"Missing input file: {args.input}")
            
        try:
            df = pd.read_csv(args.input)
        except pd.errors.EmptyDataError:
            raise ValueError("Empty file: The input dataset is empty")
        except Exception as e:
            raise ValueError(f"Invalid CSV format: {str(e)}")
            
        if df.empty:
             raise ValueError("Empty file: The input dataset has no data rows")
             
        if 'close' not in df.columns:
            raise ValueError("Missing required column: 'close'")
            
        rows_loaded = len(df)
        logging.info("Rows loaded: %d", rows_loaded)
        
        # Step 3 & 4: Rolling mean & Signal Generation
        logging.info("Processing step: Computing rolling mean (window=%d)", window)
        # We allow NaNs for the first window-1 rows and evaluate `close > NaN` as False
        df['rolling_mean'] = df['close'].rolling(window=window).mean()
        
        logging.info("Processing step: Generating binary signal")
        # `df['close'] > df['rolling_mean']` evaluates to False when rolling_mean is NaN
        df['signal'] = (df['close'] > df['rolling_mean']).astype(int)
        
        # Step 5: Metrics + timing
        rows_processed = len(df)
        signal_rate = df['signal'].mean()
        latency_ms = int((time.time() - start_time) * 1000)
        
        metrics_payload = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": float(round(signal_rate, 4)),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }
        
        logging.info("Metrics summary: signal_rate=%.4f, latency_ms=%d", signal_rate, latency_ms)
        logging.info("Job end: success")
        write_metrics(args.output, metrics_payload)
        
    except Exception as e:
        error_msg = str(e)
        logging.error("Job end with error: %s", error_msg)
        
        error_payload = {
            "version": version,
            "status": "error",
            "error_message": error_msg
        }
        write_metrics(args.output, error_payload)
        sys.exit(1) # Non-zero failure code as per Docker requirement

if __name__ == "__main__":
    main()
