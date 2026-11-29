import json
import logging
import os
import sys

from dataset.add_seeds import NEW_SEEDS

sys.path.append(os.path.abspath('model'))
from model_client import DistilLabsLLM, DEFAULT_CONVERSATION

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def main():
    try:
        with open("final_endpoint_name.txt", "r") as f:
            model_name = f.read().strip()
    except FileNotFoundError:
        print("Endpoint name file not found. Ensure deploy_final.sh finished successfully.")
        return

    try:
        with open("eval-key-new.json", "r") as f:
            secret = json.load(f)["secret"]
        client = DistilLabsLLM(
            model_name=model_name,
            base_url="https://inference.distillabs.ai/v1",
            api_key=secret
        )
    except Exception as e:
        print(f"Failed to initialize client: {e}")
        return

    try:
        with open("input/job_description.json", "r") as f:
            job_desc = json.load(f)
            system_prompt = job_desc["task_description"]
    except FileNotFoundError:
        print("job_description.json not found.")
        return
        
    print(f"Starting evaluation of {len(NEW_SEEDS)} challenging seeds using new SLM endpoint: {model_name}...")
    
    results = []
    
    for i, seed in enumerate(NEW_SEEDS):
        print(f"\n[{i+1}/{len(NEW_SEEDS)}] Testing Case: {seed['id']}")
        
        conversation = [
            {"role": "system", "content": system_prompt}, 
            {"role": "user", "content": f"Extract the fund report fields from this founder update.\n\nUpdate:\n{seed['input']}"}
        ]
        
        try:
            answer = client.invoke(conversation)
            extracted_json = answer.model_dump_json(exclude_none=True)
            print(f"New SLM Output:\n{extracted_json}")
            
            results.append({
                "id": seed['id'],
                "input": seed['input'],
                "lfm_output": extracted_json,
                "ground_truth": seed['output']
            })
            
        except Exception as e:
            print(f"Error during inference: {e}")
            break
            
    with open("new_slm_evaluation_results.txt", "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")

if __name__ == "__main__":
    main()
