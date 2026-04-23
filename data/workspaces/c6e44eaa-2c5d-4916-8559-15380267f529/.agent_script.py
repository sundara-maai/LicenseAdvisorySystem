def generate_datasets():
    """Generates demo datasets for IBM software deployments and entitlements."""
    # Deployment data: List of active software instances and their core usage
    deployments = [
        {"product": "IBM DB2", "instance": "DB2_PROD_01", "cores": 8},
        {"product": "IBM DB2", "instance": "DB2_DEV_01", "cores": 4},
        {"product": "IBM WebSphere", "instance": "WAS_APP_01", "cores": 16},
        {"product": "IBM WebSphere", "instance": "WAS_APP_02", "cores": 16},
        {"product": "IBM MQ", "instance": "MQ_BUS_01", "cores": 4},
        {"product": "IBM MQ", "instance": "MQ_BUS_02", "cores": 4},
        {"product": "IBM MQ", "instance": "MQ_BUS_03", "cores": 4},
        {"product": "IBM Cloud Pak", "instance": "CP4I_NODE_01", "cores": 32},
        {"product": "IBM WebLogic (Shadow IT)", "instance": "UNAUTH_01", "cores": 4}
    ]

    # Entitlement data: Product name, entitled cores, and cost per core for overage/unlicensed usage
    entitlements = {
        "IBM DB2": {"entitled_cores": 10, "unit_cost": 500.0},
        "IBM WebSphere": {"entitled_cores": 32, "unit_cost": 250.0},
        "IBM MQ": {"entitled_cores": 10, "unit_cost": 150.0},
        "IBM Cloud Pak": {"entitled_cores": 16, "unit_cost": 1200.0}
    }
    
    return deployments, entitlements

def run_compliance_audit():
    """Performs the licensing math and generates the audit report."""
    deployments, entitlements = generate_datasets()
    
    # 1. Aggregate usage per product
    usage_summary = {}
    for dep in deployments:
        product = dep["product"]
        usage_summary[product] = usage_summary.get(product, 0) + dep["cores"]

    # 2. Calculate compliance metrics
    audit_results = []
    total_risk_exposure = 0.0
    
    # We iterate through all products found in deployments to ensure we catch unlicensed software
    for product, used_cores in usage_summary.items():
        entitlement = entitlements.get(product)
        
        if entitlement:
            entitled_cores = entitlement["entitled_cores"]
            unit_cost = entitlement["unit_cost"]
        else:
            # If no entitlement exists, it is considered 0 entitled cores and high risk
            entitled_cores = 0
            unit_cost = 2000.0  # Default penalty/market rate for unlicensed software
        
        gap = used_cores - entitled_cores
        risk_cost = 0.0
        
        if gap > 0:
            status = "NON-COMPLIANT (OVER-DEPLOYED)"
            risk_cost = gap * unit_cost
            total_risk_exposure += risk_cost
        elif gap < 0:
            status = "COMPLIANT (UNDER-UTILIZED)"
            risk_cost = 0.0
        else:
            status = "COMPLIANT (OPTIMAL)"
            risk_cost = 0.0
            
        # Handle the specific case of completely unlicensed software
        if not entitlement:
            status = "NON-COMPLIANT (UNLICENSED)"
            risk_cost = used_cores * unit_cost
            total_risk_exposure += risk_cost

        audit_results.append({
            "product": product,
            "used": used_cores,
            "entitled": entitled_cores,
            "gap": gap,
            "status": status,
            "risk": risk_cost
        })

    # 3. Print the Audit Report
    print("=" * 110)
    print(f"{'IBM SOFTWARE LICENSE COMPLIANCE AUDIT REPORT':^110}")
    print("=" * 110)
    header = f"{'Product':<30} | {'Used':<6} | {'Entitled':<8} | {'Gap':<6} | {'Status':<30} | {'Risk (USD)':<10}"
    print(header)
    print("-" * 110)

    for res in audit_results:
        print(f"{res['product']:<30} | {res['used']:<6} | {res['entitled']:<8} | {res['gap']:<6} | {res['status']:<30} | ${res['risk']:>9.2f}")

    print("-" * 110)
    print(f"{'TOTAL POTENTIAL FINANCIAL RISK EXPOSURE:':<85} ${total_risk_exposure:>15.2f}")
    print("=" * 110)

if __name__ == "__main__":
    run_compliance_audit()