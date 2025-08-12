import json

file_path = 'extracted_pdf_text.json'
output_dir = 'raw_text.txt'

with open(file_path, 'rt', encoding='utf-8') as f_in:
    data = json.load(f_in)

with open(output_dir, 'w' ,encoding='utf-8') as f_out:
    json.dump(data['text'], f_out, indent=4)