from src.document_loader import extract_text_from_pdf_file
import os

# Define the path to your PDF file
# Replace this with the actual path to one of your PDF files, e.g.,
# pdf_file_path = "D:/Rag-chatbot/agent-base/data/pdfs/kernellix-corporate-profile-simple.pdf"
pdf_file_path = "./data/pdfs/kernellix-corporate-profile-simple.pdf" # Using the dummy file for demonstration

# Ensure the path is absolute



# Call the function to extract text
extracted_data = extract_text_from_pdf_file(pdf_file_path)

# Print the extracted text and source path
if extracted_data["text"]:
    print(f"Text extracted from: {extracted_data['source_path']}")
    print("--- Extracted Content (first 500 chars) ---")
    print(extracted_data['text'][:500])
    print("...")
else:
    print(f"Could not extract text from {extracted_data['source_path']}. Check if the file exists and is a searchable PDF.")

# If you want to save it to a JSON file:
import json

output_json_path = "extracted_pdf_text.json"
with open(output_json_path, "w", encoding="utf-8") as f:
    json.dump(extracted_data, f, ensure_ascii=False, indent=4)

print(f"\nExtracted data saved to {output_json_path}")