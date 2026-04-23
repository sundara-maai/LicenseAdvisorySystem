import random
import csv

def generate_demo_data(num_products=5, seed=42):
    random.seed(seed)
    departments = ["Engineering", "Marketing", "Sales", "HR", "Finance"]
    products = []
    for i in range(1, num_products + 1):
        product_name = f"Product {chr(64 + i)}"
        department = random.choice(departments)
        installed = random.randint(50, 200)
        entitled = random.randint(50, 200)
        cost_per_license = round(random.uniform(20, 100), 2)
        products.append({
            "product": product_name,
            "department": department,
            "installed": installed,
            "entitled": entitled,
            "cost_per_license": cost_per_license
        })
    return products

def analyze_licenses(products):
    analysis = []
    for p in products:
        installed = p["installed"]
        entitled = p["entitled"]
        cost = p["cost_per_license"]
        if installed > entitled:
            status = "Under‑licensed"
            recommendation = "Purchase additional licenses."
            diff = installed - entitled
            cost_change = diff * cost
        elif installed < entitled:
            status = "Over‑licensed"
            recommendation = "Consider reducing licenses to installed count."
            diff = entitled - installed
            cost_change = -diff * cost  # savings
        else:
            status = "Compliant"
            recommendation = "No action needed."
            diff = 0
            cost_change = 0.0
        analysis.append({
            "product": p["product"],
            "department": p["department"],
            "installed": installed,
            "entitled": entitled,
            "status": status,
            "recommendation": recommendation,
            "cost_change": cost_change
        })
    return analysis

def aggregate_by_department(analysis):
    dept_totals = {}
    for a in analysis:
        dept = a["department"]
        if dept not in dept_totals:
            dept_totals[dept] = {
                "total_installed": 0,
                "total_entitled": 0,
                "over_licensed": 0,
                "under_licensed": 0,
                "potential_savings": 0.0
            }
        dept_totals[dept]["total_installed"] += a["installed"]
        dept_totals[dept]["total_entitled"] += a["entitled"]
        if a["status"] == "Over‑licensed":
            dept_totals[dept]["over_licensed"] += 1
        elif a["status"] == "Under‑licensed":
            dept_totals[dept]["under_licensed"] += 1
        dept_totals[dept]["potential_savings"] += a["cost_change"]
    return dept_totals

def print_summary(analysis, dept_totals):
    print("\nCompliance Summary Table")
    header = f"{'Product':<10} {'Dept':<12} {'Installed':<10} {'Entitled':<10} {'Status':<15} {'Recommendation'}"
    print(header)
    print("-" * len(header))
    for a in analysis:
        print(f"{a['product']:<10} {a['department']:<12} {a['installed']:<10} {a['entitled']:<10} {a['status']:<15} {a['recommendation']}")
    print("\nDepartment Aggregates")
    dept_header = f"{'Department':<12} {'Total Installed':<15} {'Total Entitled':<15} {'Over‑licensed':<15} {'Under‑licensed':<15} {'Potential Savings ($)'}"
    print(dept_header)
    print("-" * len(dept_header))
    for dept, totals in dept_totals.items():
        savings = f"{totals['potential_savings']:.2f}"
        print(f"{dept:<12} {totals['total_installed']:<15} {totals['total_entitled']:<15} {totals['over_licensed']:<15} {totals['under_licensed']:<15} {savings}")

def write_csv(analysis, filename="compliance_summary.csv"):
    with open(filename, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Product", "Department", "Installed", "Entitled", "Status", "Recommendation"])
        for a in analysis:
            writer.writerow([a["product"], a["department"], a["installed"], a["entitled"], a["status"], a["recommendation"]])
    print(f"\nSummary written to {filename}")

def main():
    products = generate_demo_data()
    analysis = analyze_licenses(products)
    dept_totals = aggregate_by_department(analysis)
    print_summary(analysis, dept_totals)
    write_csv(analysis)

if __name__ == "__main__":
    main()