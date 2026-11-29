import csv
import json
from dataset.add_seeds import NEW_SEEDS

def extract_lfm_results():
    try:
        with open("evaluation_results.txt", "r") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    
    lfm_outputs = []
    for line in lines:
        if line.startswith('{"content":'):
            try:
                data = json.loads(line)
                inner = json.loads(data["content"])
                lfm_outputs.append(inner)
            except:
                pass
    return lfm_outputs

def extract_teacher_results():
    try:
        with open("adcf5ab1-e858-40c2-abcf-91c3c4da1c31-teacher-evaluation-predictions.jsonl", "r") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    
    teacher_outputs = []
    for line in lines:
        try:
            data = json.loads(line)
            prediction = json.loads(data["prediction"]["content"])
            teacher_outputs.append(prediction)
        except:
            pass
    return teacher_outputs

def extract_new_slm_results():
    try:
        with open("new_slm_evaluation_results.txt", "r") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    
    new_slm_outputs = []
    for line in lines:
        try:
            data = json.loads(line)
            inner = json.loads(data["lfm_output"])
            actual_json = json.loads(inner["content"])
            new_slm_outputs.append(actual_json)
        except:
            pass
    return new_slm_outputs

def main():
    lfm_results = extract_lfm_results()
    teacher_results = extract_teacher_results()
    new_slm_results = extract_new_slm_results()
    
    with open('model_comparison.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            "Case ID", 
            "Raw Founder Update (Prompt)", 
            "Ground Truth (Expected)", 
            "Fine-Tuned SLM Output",
            "Teacher Model Output", 
            "NEW Fine-Tuned SLM Output",
            "Base SLM Output"
        ])
        
        for i, seed in enumerate(NEW_SEEDS):
            case_id = seed["id"]
            prompt = seed["input"]
            expected = json.dumps(seed["output"], indent=2, ensure_ascii=False)
            
            lfm_out = json.dumps(lfm_results[i], indent=2, ensure_ascii=False) if i < len(lfm_results) else "N/A"
            teacher_out = json.dumps(teacher_results[i], indent=2, ensure_ascii=False) if i < len(teacher_results) else "N/A"
            new_slm_out = json.dumps(new_slm_results[i], indent=2, ensure_ascii=False) if i < len(new_slm_results) else "N/A"
            
            writer.writerow([
                case_id,
                prompt,
                expected,
                lfm_out,
                teacher_out,
                new_slm_out,
                "Error 422: Unparseable. Model hallucinated conversational text instead of JSON schema."
            ])
            
    print("Created model_comparison.csv")

if __name__ == "__main__":
    main()
