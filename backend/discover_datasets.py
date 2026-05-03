import os
from datasets import load_dataset

def test_dataset(repo_slug):
    print(f"\n--- Testing Dataset: {repo_slug} ---")
    try:
        # Load just the train split
        ds = load_dataset(repo_slug, split='train', streaming=True)
        # Get first row
        first_row = next(iter(ds))
        print("Columns available:", list(first_row.keys()))
        print("Sample data:", first_row)
    except Exception as e:
        print("Failed to load or stream:", e)

def main():
    print("Gathering metadata for Indian Acts Datasets from Hugging Face...")
    datasets_to_test = [
        "harshitv804/Indian_Penal_Code",
        "Techmaestro369/indian-legal-texts-finetuning",
        "Hrutik2003/Bns_Law_Rag_DB",
        "ParimalThakre/combined_legal_datasets"
    ]
    
    for repo in datasets_to_test:
        test_dataset(repo)

if __name__ == "__main__":
    main()
