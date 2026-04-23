#!/usr/bin/env python3
"""
MicroFocus Installations & Entitlements Audit
Author: Licensing Audit Executor
"""

import pandas as pd
import json
import logging
import sys
from pathlib import Path

# ------------------------------------------------------------------
# Setup logging
# ------------------------------------------------------------------
logging.basicConfig(
    filename='audit.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s'
)

def main():
    try:
        # ------------------------------------------------------------------
        # 1. Load Installations
        # ------------------------------------------------------------------
        installations_file = Path('installations.csv')
        if not installations_file.exists():
            logging.error(f"Installations file not found: {installations_file}")
            sys.exit(1)
        inst_df = pd.read_csv(installations_file)
        print("\n=== Raw Installations Data ===")
        print(inst_df.head())

        # Filter for MicroFocus products
        inst_df = inst_df[inst_df['product_name'].str.contains('MicroFocus', case=False, na=False)]
        print("\n=== Filtered MicroFocus Installations ===")
        print(inst_df.head())

        # ------------------------------------------------------------------
        # 2. Load Entitlements
        # ------------------------------------------------------------------
        entitlements_file = Path('entitlements.json')
        if not entitlements_file.exists():
            logging.error(f"Entitlements file not found: {entitlements_file}")
            sys.exit(1)
        with open(entitlements_file, 'r', encoding='utf-8') as f:
            ent_data = json.load(f)
        ent_df = pd.DataFrame(ent_data)
        print("\n=== Raw Entitlements Data ===")
        print(ent_df.head())

        # Keep only entitlements for our installations
        ent_df = ent_df[ent_df['install_id'].isin(inst_df['install_id'])]
        print("\n=== Filtered Entitlements for MicroFocus Installations ===")
        print(ent_df.head())

        # ------------------------------------------------------------------
        # 3. Load Usage (optional)
        # ------------------------------------------------------------------
        usage_file = Path('usage.log')
        if usage_file.exists():
            usage_df = pd.read_csv(usage_file, sep='\t', names=['timestamp', 'install_id', 'entitlement_name', 'usage_amount'])
            usage_df = usage_df[usage_df['install_id'].isin(inst_df['install_id'])]
            print("\n=== Usage Data ===")
            print(usage_df.head())
        else:
            usage_df = None
            print("\n=== No usage.log found, skipping usage calculations ===")

        # ------------------------------------------------------------------
        # 4. Merge Installations with Entitlements
        # ------------------------------------------------------------------
        merged = pd.merge(inst_df, ent_df, on='install_id', how='left')
        print("\n=== Merged Installations & Entitlements ===")
        print(merged.head())

        # ------------------------------------------------------------------
        # 5. Group by installation to list entitlements
        # ------------------------------------------------------------------
        grouped = (
            merged
            .groupby(['install_id', 'product_name', 'version'])
            .agg(
                entitlements=('entitlement_name', lambda x: list(x.dropna())),
                total_quantity=('quantity', 'sum')
            )
            .reset_index()
        )
        print("\n=== Grouped Entitlements per Installation ===")
        print(grouped.head())

        # ------------------------------------------------------------------
        # 6. Optional Usage Metrics
        # ------------------------------------------------------------------
        if usage_df is not None:
            usage_agg = (
                usage_df
                .groupby(['install_id', 'entitlement_name'])
                .agg(avg_usage=('usage_amount', 'mean'))
                .reset_index()
            )
            print("\n=== Average Usage per Entitlement ===")
            print(usage_agg.head())

            # Merge usage with entitlement quantities
            usage_ratio = (
                usage_agg
                .merge(ent_df[['install_id', 'entitlement_name', 'quantity']], on=['install_id', 'entitlement_name'], how='left')
                .assign(usage_ratio=lambda df: df['avg_usage'] / df['quantity'])
            )
            print("\n=== Usage Ratio (Avg Usage / Quantity) ===")
            print(usage_ratio.head())

        # ------------------------------------------------------------------
        # 7. Export Results
        # ------------------------------------------------------------------
        output_file = Path('microfocus_installations_entitlements.csv')
        grouped.to_csv(output_file, index=False)
        print(f"\n=== Exported grouped data to {output_file} ===")

        print("\nAudit completed successfully.")

    except Exception as e:
        logging.exception("An unexpected error occurred during the audit.")
        print(f"\nERROR: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()