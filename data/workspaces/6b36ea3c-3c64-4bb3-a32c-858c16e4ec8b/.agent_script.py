import random
from collections import Counter, defaultdict

# Seed for reproducibility
random.seed(42)

# Define departments and products with entitlements
departments = ["Finance", "HR", "Engineering", "Sales", "Support"]
products = ["IBM DB2", "IBM WebSphere", "IBM MQ", "IBM Cognos"]
entitlements = {
    "IBM DB2": 50,
    "IBM WebSphere": 60,
    "IBM MQ": 40,
    "IBM Cognos": 30
}
license_cost = 1000  # cost per license in dollars

# Generate 200 installation records
installations = []
for i in range(200):
    prod = random.choice(products)
    dept = random.choice(departments)
    installations.append({"id": i+1, "product": prod, "department": dept})

# Count deployments per product
deploy_counts = Counter()
# Count deployments per department per product
dept_product_counts = defaultdict(lambda: Counter())

for inst in installations:
    prod = inst["product"]
    dept = inst["department"]
    deploy_counts[prod] += 1
    dept_product_counts[dept][prod] += 1

# Prepare compliance data per product
compliance = {}
total_over_savings = 0
total_under_cost = 0

for prod in products:
    deployed = deploy_counts[prod]
    entitlement = entitlements[prod]
    diff = deployed - entitlement
    if diff > 0:
        status = "Over‑licensed"
        cost_impact = diff * license_cost
        total_over_savings += cost_impact
    elif diff < 0:
        status = "Under‑licensed"
        cost_impact = abs(diff) * license_cost
        total_under_cost += cost_impact
    else:
        status = "Compliant"
        cost_impact = 0
    compliance[prod] = {
        "deployed": deployed,
        "entitlement": entitlement,
        "status": status,
        "difference": diff,
        "cost_impact": cost_impact
    }

# Output report
print("\n=== IBM Licensing Compliance Report ===\n")

print("Installation Summary by Product:")
print("{:<15} {:>10} {:>12} {:>15} {:>12} {:>15}".format(
    "Product", "Deployed", "Entitlement", "Status", "Difference", "Cost Impact ($)"))
print("-" * 80)
for prod in products:
    data = compliance[prod]
    print("{:<15} {:>10} {:>12} {:>15} {:>12} {:>15}".format(
        prod,
        data["deployed"],
        data["entitlement"],
        data["status"],
        data["difference"],
        f"{data['cost_impact']:,}"
    ))
print()

print("Installation Summary by Department:")
print("{:<12} {:>15} {:>15} {:>15} {:>15}".format(
    "Department", "IBM DB2", "IBM WebSphere", "IBM MQ", "IBM Cognos"))
print("-" * 80)
for dept in departments:
    counts = dept_product_counts[dept]
    print("{:<12} {:>15} {:>15} {:>15} {:>15}".format(
        dept,
        counts.get("IBM DB2", 0),
        counts.get("IBM WebSphere", 0),
        counts.get("IBM MQ", 0),
        counts.get("IBM Cognos", 0)
    ))
print()

print("Compliance Summary:")
print(f"Total Over‑licensed Cost Savings Potential: ${total_over_savings:,}")
print(f"Total Under‑licensed Cost Requirement:      ${total_under_cost:,}")
print()

print("Recommendations:")
for prod in products:
    data = compliance[prod]
    if data["status"] == "Over‑licensed":
        print(f"- Reduce {prod} licenses by {data['difference']} to avoid unnecessary cost.")
    elif data["status"] == "Under‑licensed":
        print(f"- Acquire {abs(data['difference'])} additional {prod} licenses to meet demand.")
    else:
        print(f"- {prod} is compliant; no action needed.")
print("\n=== End of Report ===\n")