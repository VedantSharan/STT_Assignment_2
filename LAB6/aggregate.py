import os, json, csv

# Top 25 CWEs (2024)
TOP25_CWE = {
    "CWE-79","CWE-787","CWE-89","CWE-352","CWE-22","CWE-125","CWE-78",
    "CWE-416","CWE-862","CWE-434","CWE-94","CWE-20","CWE-77",
    "CWE-287","CWE-269","CWE-502","CWE-200","CWE-863","CWE-918",
    "CWE-119","CWE-476","CWE-798","CWE-190","CWE-400","CWE-306"
}

projects = ["networkx", "intentkit", "exabgp"]
tools = ["bandit", "semgrep", "snyk"]
base_path = "results"

rows = []

def extract_cwes(file_path, tool):
    cwes = []
    if not os.path.exists(file_path):
        print(f"Skipping missing file: {file_path}")
        return cwes

    try:
        with open(file_path, "r") as f:
            data = json.load(f)

        # Bandit
        if tool == "bandit":
            for item in data.get("results", []):
                cwe = item.get("issue_cwe", {}).get("id")
                if cwe:
                    cwes.append(f"CWE-{cwe}")

        # Semgrep
        elif tool == "semgrep":
            for item in data.get("results", []):
                meta = item.get("extra", {}).get("metadata", {})
                for cwe in meta.get("cwe", []):
                    cwes.append(cwe.strip())

        # Snyk 
        elif tool == "snyk":
            runs = data.get("runs", [])
            for run in runs:
                
                rule_to_cwes = {}
                rules = run.get("tool", {}).get("driver", {}).get("rules", [])
                
                for rule in rules:
                    rule_id = rule.get("id")
                    
                    cwe_list = rule.get("properties", {}).get("cwe", [])
                    
                    if cwe_list:
                        if rule_id not in rule_to_cwes:
                            rule_to_cwes[rule_id] = []
                        for cwe in cwe_list:
                            
                            if not cwe.startswith("CWE-"):
                                cwe = f"CWE-{cwe}"
                            rule_to_cwes[rule_id].append(cwe)
                
                
                for result in run.get("results", []):
                    rule_id = result.get("ruleId")
                    if rule_id and rule_id in rule_to_cwes:
                        cwes.extend(rule_to_cwes[rule_id])

    except Exception as e:
        print(f"Error reading {file_path}: {e}")

    return cwes


# --- Aggregate all findings ---
for project in projects:
    for tool in tools:
        
        file_path = f"{base_path}/{project}/{tool}.json"
        if not os.path.exists(file_path):
            file_path = f"{base_path}/{project}/{tool}.sarif"
        
        if not os.path.exists(file_path):
            print(f"Missing: {file_path}")
            continue
            
        cwe_list = extract_cwes(file_path, tool)
        cwe_count = {}
        for cwe in cwe_list:
            cwe_count[cwe] = cwe_count.get(cwe, 0) + 1

        for cwe, count in cwe_count.items():
            rows.append([
                project,
                tool,
                cwe,
                count,
                "Yes" if cwe in TOP25_CWE else "No"
            ])

# --- Write consolidated CSV ---
os.makedirs("consolidated", exist_ok=True)
csv_path = "consolidated/consolidated_findings.csv"

with open(csv_path, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Project_name", "Tool_name", "CWE_ID", "Number_of_Findings", "Is_In_CWE_Top_25?"])
    writer.writerows(rows)

print(f"Consolidated CSV created at {csv_path}")
print(f"Total entries: {len(rows)}")