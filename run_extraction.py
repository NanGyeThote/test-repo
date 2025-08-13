from src.document_loader import extract_text_from_pdf_file, extract_text_from_file
import os
import json
from pathlib import Path

# Define the path to your data directory
data_dir = "./data"


SUPPORTED_EXTS = {".pdf", ".csv", ".txt", ".md", ".json"}


def find_supported_files(directory):
    """Find all supported files in the given directory and subdirectories."""
    found_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in SUPPORTED_EXTS:
                found_files.append(os.path.join(root, file))
    return found_files


# Find all supported files
input_files = find_supported_files(data_dir)

if not input_files:
    print(f"No supported files found in {data_dir}")
    exit()

print(f"Found {len(input_files)} supported files:")
for path in input_files:
    print(f"  - {path}")


all_extracted_data = []

for file_path in input_files:
    print(f"\nProcessing: {file_path}")

    try:

        extracted_data = extract_text_from_file(file_path)

        if extracted_data["text"]:
            print(
                f"  ✓ Successfully extracted text ({len(extracted_data['text'])} characters)"
            )
            all_extracted_data.append(extracted_data)
        else:
            print(f"  ✗ Could not extract text from {file_path}")
            # Still add the failed extraction for record keeping
            all_extracted_data.append(extracted_data)

    except Exception as e:
        print(f"  ✗ Error processing {file_path}: {str(e)}")
        # Add error information to the data
        all_extracted_data.append(
            {"source_path": file_path, "text": "", "error": str(e)}
        )

# Print summary
successful_extractions = sum(1 for data in all_extracted_data if data.get("text"))
print(f"\n--- Summary ---")
print(f"Total files processed: {len(input_files)}")
print(f"Successful extractions: {successful_extractions}")
print(f"Failed extractions: {len(input_files) - successful_extractions}")


output_json_path = "extracted_pdf_text.json"
with open(output_json_path, "w", encoding="utf-8") as f:
    json.dump(all_extracted_data, f, ensure_ascii=False, indent=4)

print(f"\nAll extracted data saved to {output_json_path}")

# Optional: Print a sample of extracted text from the first successful extraction
if all_extracted_data:
    first_successful = next(
        (data for data in all_extracted_data if data.get("text")), None
    )
    if first_successful:
        print(f"\n--- Sample Content from {first_successful['source_path']} ---")
        print(first_successful["text"][:500])
        print("...")
