import os
from datasets import load_dataset


def main():
    print('📥 Downloading BNS dataset from Hugging Face...')
    ds = load_dataset('navaneeth005/BNS_definitions', split='train')

    output_dir = 'data/BNS'
    os.makedirs(output_dir, exist_ok=True)

    count = 0
    for row in ds:
        try:
            sec = str(row.get('Section', '')).strip()
            text = str(row.get('Text', '')).strip()
            
            if not sec or not text:
                continue
                
            file_content = f"Bharatiya Nyaya Sanhita (BNS), 2023\nSection {sec}\n\nDescription:\n{text}\n"
            
            filename = f"BNS_Sec_{sec}.txt"
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(file_content)
                
            count += 1
        except Exception as e:
            print(f"Error on section {row.get('Section')}: {e}")

    print(f"✅ Successfully wrote {count} BNS section files to {output_dir}/")
    print("🚀 Next step: run 'python build_index.py' to embed them!")


if __name__ == "__main__":
    main()
