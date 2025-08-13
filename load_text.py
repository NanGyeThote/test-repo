import json

file_path = "extracted_pdf_text.json"
output_dir = "raw_text.txt"

with open(file_path, "rt", encoding="utf-8") as f_in:
    data = json.load(f_in)

# Check if data is a list (from the new extraction script)
if isinstance(data, list):
    print(f"Found {len(data)} extracted PDF documents")

    with open(output_dir, "w", encoding="utf-8") as f_out:
        for i, doc in enumerate(data, 1):
            source_path = doc.get("source_path", f"Document {i}")
            text_content = doc.get("text", "")
            error_info = doc.get("error", "")

            # Write header for each document
            f_out.write(f"\n{'='*80}\n")
            f_out.write(f"DOCUMENT {i}: {source_path}\n")
            f_out.write(f"{'='*80}\n\n")

            if error_info:
                f_out.write(f"ERROR: {error_info}\n\n")
            elif text_content:
                f_out.write(text_content)
                f_out.write("\n\n")
            else:
                f_out.write("No text content extracted\n\n")

    print(f"All extracted text saved to {output_dir}")

else:
    # Handle the old single-document format for backward compatibility
    print("Found single document format")
    with open(output_dir, "w", encoding="utf-8") as f_out:
        if "text" in data:
            f_out.write(data["text"])
        else:
            f_out.write("No text content found")

    print(f"Text content saved to {output_dir}")
