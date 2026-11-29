import csv
import json

def get_metrics_from_csv(csv_path="model_comparison.csv"):
    metrics = {
        "Base SLM": {"perfect_match": 0, "field_accuracy": 0, "total_fields": 0, "correct_fields": 0},
        "Legacy Fine-Tuned SLM": {"perfect_match": 0, "field_accuracy": 0, "total_fields": 0, "correct_fields": 0},
        "New Fine-Tuned SLM": {"perfect_match": 0, "field_accuracy": 0, "total_fields": 0, "correct_fields": 0},
        "Teacher Model": {"perfect_match": 0, "field_accuracy": 0, "total_fields": 0, "correct_fields": 0}
    }
    
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            total_cases = len(rows)
            
            for row in rows:
                gt = json.loads(row["Ground Truth (Expected)"])
                
                models = [
                    ("Base SLM", row["Base SLM Output"]),
                    ("Legacy Fine-Tuned SLM", row["Fine-Tuned SLM Output"]),
                    ("Teacher Model", row["Teacher Model Output"]),
                    ("New Fine-Tuned SLM", row.get("NEW Fine-Tuned SLM Output", "N/A"))
                ]
                
                for model_name, output_str in models:
                    try:
                        if output_str == "N/A" or "Error" in output_str:
                            raise ValueError("Invalid")
                        out = json.loads(output_str)
                        
                        gt_fm = gt.get("financial_metrics", {})
                        out_fm = out.get("financial_metrics", {}) if isinstance(out, dict) else {}
                        if not out_fm and model_name in ("Legacy Fine-Tuned SLM", "New Fine-Tuned SLM"):
                            # map flat schema
                            out_fm = {"arr": {"value": out.get("arr")}, "mrr": {"value": out.get("mrr")}, "gross_burn_monthly": {"value": out.get("gross_burn")}, "net_burn_monthly": {"value": out.get("net_burn_stated")}, "cash_in_bank": {"value": out.get("cash")}, "runway_months": {"value": out.get("runway_stated")}}
                            out_company = out.get("company")
                        elif not out_fm:
                            out_company = out.get("company_name") or out.get("company")
                        else:
                            out_company = out.get("company_name")
                            
                        fields = [
                            ("company", gt.get("company_name"), out_company),
                            ("arr", gt_fm.get("arr", {}).get("value"), out_fm.get("arr", {}).get("value") if out_fm else out.get("arr")),
                            ("mrr", gt_fm.get("mrr", {}).get("value"), out_fm.get("mrr", {}).get("value") if out_fm else out.get("mrr")),
                            ("gross_burn", gt_fm.get("gross_burn_monthly", {}).get("value"), out_fm.get("gross_burn_monthly", {}).get("value") if out_fm else out.get("gross_burn")),
                            ("net_burn", gt_fm.get("net_burn_monthly", {}).get("value"), out_fm.get("net_burn_monthly", {}).get("value") if out_fm else out.get("net_burn_stated")),
                            ("cash", gt_fm.get("cash_in_bank", {}).get("value"), out_fm.get("cash_in_bank", {}).get("value") if out_fm else out.get("cash")),
                        ]
                        
                        case_correct = 0
                        for name, g, l in fields:
                            metrics[model_name]["total_fields"] += 1
                            if g == l:
                                metrics[model_name]["correct_fields"] += 1
                                case_correct += 1
                                
                        if case_correct == len(fields):
                            metrics[model_name]["perfect_match"] += 1
                            
                    except Exception:
                        metrics[model_name]["total_fields"] += 6
                        
            for model_name in metrics:
                total_fields = metrics[model_name]["total_fields"]
                if total_fields > 0:
                    metrics[model_name]["field_accuracy"] = round((metrics[model_name]["correct_fields"] / total_fields) * 100, 1)
                metrics[model_name]["perfect_match_rate"] = round((metrics[model_name]["perfect_match"] / total_cases) * 100, 1) if total_cases > 0 else 0
                metrics[model_name]["total_cases"] = total_cases
                
            return metrics
            
    except Exception as e:
        print(f"Error calculating metrics: {e}")
        return {}
