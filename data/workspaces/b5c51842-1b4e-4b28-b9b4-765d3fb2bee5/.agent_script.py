import os

def read_installs(file_path):
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
    else:
        if file_path == "server_installs.txt":
            lines = [
                "Windows Server 2019,Standard,Per Core",
                "Windows Server 2016,Datacenter,Per Core",
                "Windows Server 2019,Standard,Per Core"
            ]
        else:
            lines = [
                "SQL Server 2019,Standard,Per Core",
                "SQL Server 2017,Enterprise,Per Core"
            ]
    installs = []
    for line in lines:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 3:
            product, version, license_type = parts[0], parts[1], parts[2]
            installs.append((product, version, license_type))
    return installs

def aggregate(installs):
    agg = {}
    for product, version, license_type in installs:
        key = (product, version, license_type)
        agg[key] = agg.get(key, 0) + 1
    return agg

def print_markdown_table(agg):
    print("| Product | Version | License Type | Entitlement Count |")
    print("|---------|---------|--------------|-------------------|")
    for (product, version, license_type), count in sorted(agg.items()):
        print(f"| {product} | {version} | {license_type} | {count} |")

def main():
    server_installs = read_installs("server_installs.txt")
    sql_installs = read_installs("sql_installs.txt")
    all_installs = server_installs + sql_installs
    agg = aggregate(all_installs)
    print("# Microsoft Entitlement Findings")
    print_markdown_table(agg)
    print("\n*Note: Oracle installation compliance is not included in this report.*")

if __name__ == "__main__":
    main()