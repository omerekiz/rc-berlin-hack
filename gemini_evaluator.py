import os
import csv
from google import genai
from google.genai import types

def analyze_models_with_gemini(csv_path="model_comparison.csv"):
    """
    Reads the model comparison CSV and uses Gemini to analyze the performance
    of the different models as a VC Finance Manager.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "Error: GEMINI_API_KEY environment variable not set. Please set it to run the Gemini analysis."
        
    client = genai.Client(api_key=api_key)
    
    # Read the CSV data
    csv_data = ""
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            csv_data = f.read()
    except FileNotFoundError:
        return "Error: model_comparison.csv not found."

    prompt = f"""
    You are an expert VC Finance Manager and Data Scientist. 
    I am providing you with a CSV containing evaluation results for an institutional portfolio reporting extraction task.
    We are comparing three models:
    1. Ground Truth (Expected Output)
    2. Fine-Tuned SLM (LFM+LoRA)
    3. Base SLM (Untrained)

    Please analyze the failures and successes of the Fine-Tuned SLM compared to the Ground Truth. 
    Specifically look for:
    - Hallucinations (making up numbers, names, or metrics)
    - Missing data handling (did it properly output null/is_missing when data wasn't in the prompt?)
    - Categorization (did it confuse highlights and lowlights?)

    Output a clean, concise Markdown report summarizing your findings. Do not include raw JSON in your output, just the analytical insights.

    Here is the CSV data:
    {csv_data}
    """

    try:
        response = client.models.generate_content(
            model='gemini-3.5-flash',
            contents=prompt,
        )
        return response.text
    except Exception as e:
        return f"Gemini API Error: {str(e)}"

if __name__ == "__main__":
    # Test the function if run directly
    print(analyze_models_with_gemini())
