import asyncio
import aiohttp
import json
import csv
import os

async def evaluate_case(session, url, api_key, model_name, case):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # We use the system prompt from the dataset or config if needed
    with open('input/job_description.json', 'r') as f:
        system_prompt = json.load(f)['task_description']
        
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Extract the fund report fields from this founder update.\n\nUpdate:\n{case['prompt']}"}
        ]
    }
    
    try:
        async with session.post(url, headers=headers, json=payload, timeout=60) as resp:
            resp_data = await resp.json()
            # Handle potential nested JSON content
            content_str = resp_data["choices"][0]["message"]["content"]
            try:
                content_json = json.loads(content_str)
                if "content" in content_json:
                    content_json = json.loads(content_json["content"])
            except:
                pass # Already clean or unparseable
            return content_json
    except Exception as e:
        return {"Error": str(e)}

async def run_evaluation():
    # Load 200 cases
    try:
        with open("dataset_200/test.jsonl", "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print("Dataset not found!")
        return

    cases = []
    for line in lines:
        row = json.loads(line)
        # prompt and expected output
        prompt = row["messages"][0]["content"]
        if "Update:\n" in prompt:
            prompt = prompt.split("Update:\n")[1]
            
        expected = json.loads(row["messages"][1]["content"])
        cases.append({"prompt": prompt, "expected": expected})
    
    # Since it's a test set, there are 206 cases. We evaluate all.
    url = "https://inference.distillabs.ai/v1/chat/completions"
    
    # Legacy model
    with open("eval-key.json", "r") as f:
        legacy_key = json.load(f)["secret"]
    legacy_model = "fundaudit-eval-on2ScP"
    
    legacy_results = []
    
    async with aiohttp.ClientSession() as session:
        print(f"Starting evaluation of {len(cases)} cases on {legacy_model}...")
        tasks = []
        for case in cases:
            tasks.append(evaluate_case(session, url, legacy_key, legacy_model, case))
        
        results = await asyncio.gather(*tasks)
        legacy_results = results

    # Write results
    with open("legacy_200_results.json", "w") as f:
        json.dump(legacy_results, f, indent=2)
        
    print("Done! Saved to legacy_200_results.json")

if __name__ == "__main__":
    asyncio.run(run_evaluation())
