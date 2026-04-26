import pandas as pd
import os
import json

class SQLServerCalculator:
    def __init__(self, inventory_path, entitlement_path, rulebook_path):
        self.inventory_path = inventory_path
        self.entitlement_path = entitlement_path
        self.rulebook_path = rulebook_path

    def calculate(self, edition_focus):
        """
        edition_focus: e.g., 'Enterprise' or 'Standard'
        """
        # Load Inventory
        inv_df = pd.read_csv(self.inventory_path)
        
        # Load Entitlements
        ent_df = pd.read_excel(self.entitlement_path)

        # 1. Filter Inventory by Edition
        # We handle case-insensitive checks
        filtered_inv = inv_df[inv_df['Edition'].str.contains(edition_focus, case=False, na=False)].copy()
        
        under_utilized_servers = []
        enterprise_candidates = []

        # Explicitly derive from hardware metrics (ignore pre-calculated 'Core' column per user request)
        def calc_cores(row):
            nonlocal under_utilized_servers, enterprise_candidates
            
            # Derive from hardware metrics (CPU count * CPU core count * CPU core thread)
            cpu_count = float(row.get('CPU count', 1) or 1)
            core_count = float(row.get('CPU core count', 1) or 1)
            threads = float(row.get('CPU core thread', 1) or 1)
            
            c = cpu_count * core_count * threads
            server_name = row.get('Name', 'Unknown')
            
            # Optimization 1: Under-utilized (uses < 4 cores but billed for 4)
            if c < 4:
                under_utilized_servers.append(server_name)
                
            # Optimization 2: Enterprise Candidate (physical server with > 12 cores)
            is_virtual = str(row.get('Is Virtual', '')).lower()
            if c > 12 and is_virtual in ['false', 'no', '0']:
                enterprise_candidates.append(server_name)
                
            # Enforce 4-core minimum per instance
            return max(c, 4)

        filtered_inv['Required Licenses'] = filtered_inv.apply(calc_cores, axis=1)

            
        total_consumed = float(filtered_inv['Required Licenses'].sum())
        installed_servers = filtered_inv['Name'].unique().tolist()

        # 3. Calculate Entitlements
        # Filter item names by the edition focus
        filtered_ent = ent_df[ent_df['Item Name'].str.contains(edition_focus, case=False, na=False)].copy()
        
        total_purchased = 0.0
        for _, row in filtered_ent.iterrows():
            qty = row['Quantity Ordered']
            item_name = str(row['Item Name']).lower()
            
            # Skip CALs
            if 'cal' in item_name:
                continue
                
            # If Enterprise edition, we must ONLY count 'Core' licenses, as Server+CAL licenses don't cover core consumption
            if 'enterprise' in edition_focus.lower() and 'core' not in item_name:
                continue

            # If it's a 2L (2-pack) license, it covers 2 cores
            if '2l' in item_name:
                total_purchased += float(qty) * 2
            # Per user rulebook, 1 standard entitlement covers 4 cores
            elif 'standard' in edition_focus.lower():
                total_purchased += float(qty) * 4
            else:
                total_purchased += float(qty)

        variance = total_purchased - total_consumed
        is_compliant = variance >= 0

        opt_hints = []
        if under_utilized_servers:
            opt_hints.append(f"{len(under_utilized_servers)} server(s) are using <4 actual cores but consuming 4-core minimum licenses (Under-utilized): {', '.join(under_utilized_servers)}")
        if enterprise_candidates:
            opt_hints.append(f"{len(enterprise_candidates)} physical server(s) have >12 cores; consider moving them to Enterprise Core Edition for density savings: {', '.join(enterprise_candidates)}")
            
        opt_str = " ".join(opt_hints) if opt_hints else "No immediate hardware-based optimization targets identified."

        # Build Server Utilization Table
        server_details = []
        for _, row in filtered_inv.iterrows():
            name = row.get('Name', 'Unknown')
            is_virt = str(row.get('Is Virtual', 'Unknown')).capitalize()
            cpu_count = float(row.get('CPU count', 1) or 1)
            core_count = float(row.get('CPU core count', 1) or 1)
            threads = float(row.get('CPU core thread', 1) or 1)
            raw_cores = cpu_count * core_count * threads
            billed = row['Required Licenses']
            server_details.append(f"  | {name} | {is_virt} | {raw_cores} | {billed} |")
            
        server_table = "  | Server Name | Is Virtual | Actual Cores | Billed Cores |\n  |---|---|---|---|\n" + "\n".join(server_details)

        # Build output structure
        return {
            "status": "Compliant" if is_compliant else "Not Compliant",
            "purchased": total_purchased,
            "consumed": total_consumed,
            "variance": variance,
            "logic": f"Applied Microsoft per-core licensing model for {edition_focus} edition. Enforced 4-core minimum per instance. 2-pack (2L) licenses were multiplied by 2.",
            "optimizations": opt_str,
            "servers": installed_servers,
            "server_table": server_table,
            "edition": edition_focus
        }

def run_calculator(intent):
    """
    intent: dict like {"publisher": "Microsoft", "product": "SQL Server", "edition": "Enterprise"}
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    inventory_path = os.path.join(base_dir, 'data', 'inventory', 'SQLserver Installation.csv')
    entitlement_path = os.path.join(base_dir, 'data', 'inventory', 'Microsoft entitlement_SQL.xlsx')
    rulebook_path = os.path.join(base_dir, 'data', 'rulebooks', 'Microsoft SQL Server 2022 Licensing Core Minimums.xlsx')
    
    # Check if this is SQL server (case insensitive, forgiving for small LLMs)
    prod_str = str(intent.get("product", "")).lower()
    pub_str = str(intent.get("publisher", "")).lower()
    if "sql" in prod_str or "sql" in pub_str:
        edition_str = str(intent.get("edition", "Enterprise")).lower()
        edition = "Standard" if "standard" in edition_str else "Enterprise"
        calc = SQLServerCalculator(inventory_path, entitlement_path, rulebook_path)
        return calc.calculate(edition)
    
    return {
        "status": "Unknown",
        "purchased": 0,
        "consumed": 0,
        "variance": 0,
        "logic": "No calculator available for this product."
    }
