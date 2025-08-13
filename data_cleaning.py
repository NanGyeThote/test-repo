import argparse
import json
import re
from typing import Dict, List, Optional, Tuple


def normalize_paragraph_breaks(text: str) -> str:
    """Preserve paragraph breaks while flattening intra-paragraph newlines.

    - Convert Windows/Mac newlines to \n
    - Collapse 2+ newlines to a placeholder; turn single newlines into spaces
    - Collapse multi-space to single space
    - Restore paragraph breaks as two newlines
    """
    if not text:
        return ""

    # Normalize newlines
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")

    # Mark paragraph breaks (2+ newlines)
    normalized = re.sub(r"\n{2,}", "<<PARA>>", normalized)

    # Turn remaining single newlines into spaces
    normalized = normalized.replace("\n", " ")

    # Collapse repeated whitespace to single space
    normalized = re.sub(r"[\t ]{2,}", " ", normalized)

    # Restore paragraph breaks
    normalized = normalized.replace("<<PARA>>", "\n\n")

    return normalized.strip()


def remove_headers_and_footers(text: str, company_keyword: str = "Kernellix") -> str:
    """Remove common headers/footers like TLP labels, page numbers, and company banners."""
    if not text:
        return ""

    # Remove explicit TLP labels
    cleaned = re.sub(r"\bTLP:CLEAR\b", "", text, flags=re.IGNORECASE)

    # Remove lines that look like combined page+classification+company banners
    banner_pattern = (
        rf"^\s*\d+\s*TLP:CLEAR.*?{re.escape(company_keyword)}.*?(Unclassified)?\s*$"
    )
    cleaned = re.sub(banner_pattern, "", cleaned, flags=re.IGNORECASE | re.MULTILINE)

    # Remove generic page number lines like "Page 1 of 12" or just "Page 3"
    cleaned = re.sub(
        r"^\s*Page\s*\d+(\s*of\s*\d+)?\s*$",
        "",
        cleaned,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    # Remove trailing/leading whitespace on now-empty lines
    cleaned = re.sub(r"^\s+$", "", cleaned, flags=re.MULTILINE)
    return cleaned


def remove_special_characters(text: str) -> str:
    """Remove unusual symbols while keeping letters, numbers, and common punctuation.

    Explicitly remove bullets and pipes which are common in PDFs.
    """
    if not text:
        return ""

    # Remove common bullets and vertical bars
    text = (
        text.replace("•", " ")
        .replace("◦", " ")
        .replace("·", " ")
        .replace("▪", " ")
        .replace("|", " ")
    )

    # Allow letters, numbers, whitespace, and standard punctuation; strip the rest
    text = re.sub(r"[^\w\s\.,;:\-–—\(\)\[\]\{\}'\"\/%&\+@#\*\?!]", "", text)
    return text


def apply_targeted_phrase_fixes(text: str) -> str:
    """Fix specific spaced-out word artifacts and other known nuisances."""
    if not text:
        return ""

    replacements = {
        "S e c u r i t y": "Security",
        "C y b e r": "Cyber",
        "S e r v i c e": "Service",
        "S e r v i c e s": "Services",
        "K e r n e l l i x": "Kernellix",
    }
    for bad, good in replacements.items():
        text = re.sub(rf"\b{re.escape(bad)}\b", good, text, flags=re.IGNORECASE)

    # Conservative generic fix: collapse spaces inside very short fully spaced tokens (3–12 chars)
    # Example: "C y b e r" -> "Cyber"; avoid long lines to reduce risk
    def _compact_spaced_word(match: re.Match) -> str:
        token = match.group(0)
        return token.replace(" ", "")

    text = re.sub(r"\b(?:[A-Za-z]\s){2,11}[A-Za-z]\b", _compact_spaced_word, text)
    return text


def remove_promotional_phrases(text: str) -> str:
    if not text:
        return ""
    patterns = [
        r"Call us on Monday for 10 percent discount",
        r"Contact us for a discount",
    ]
    for pat in patterns:
        text = re.sub(pat, "", text, flags=re.IGNORECASE)
    return text


def fix_ocr_artifacts(text: str) -> str:
    if not text:
        return ""
    # Bridge split words like "InformationA ssurance" -> "Information Assurance"
    text = re.sub(r"([a-z])([A-Z])\s+([a-z])", r"\1 \2\3", text)
    # Collapse spaced digits inside numbers like "2 1 3" -> "213"
    text = re.sub(r"(?<=\b\d)\s+(?=\d\b)", "", text)
    # Remove lines that are only spaced digits
    text = re.sub(r"^\s*(?:\d\s+)+\d\s*$", "", text, flags=re.MULTILINE)
    return text


def remove_dialogue_markers(text: str, speakers: Optional[List[str]] = None) -> str:
    if not text:
        return ""
    speakers = speakers or ["You", "Safety Engineer"]
    pattern = r"^(?:" + "|".join(re.escape(s) for s in speakers) + r")\s*:\s*"
    return re.sub(pattern, "", text, flags=re.IGNORECASE | re.MULTILINE)


def remove_positional_descriptions(text: str) -> str:
    if not text:
        return ""
    return re.sub(
        r"\((?:top|bottom|left|right|center|middle)(?:\s+[a-z]+)*\)",
        "",
        text,
        flags=re.IGNORECASE,
    )


def remove_slide_markers(text: str) -> str:
    if not text:
        return ""
    lines: List[str] = []
    for line in text.splitlines():
        letters = re.findall(r"[A-Za-z]", line)
        upper = sum(1 for c in letters if c.isupper())
        ratio = (upper / len(letters)) if letters else 0.0
        if ratio >= 0.6 and re.search(r"\bSTEP\b", line):
            continue
        lines.append(line)
    return "\n".join(lines)


def remove_brochure_boilerplate(
    text: str, boilerplate_terms: Optional[List[str]] = None
) -> str:
    if not text:
        return ""
    boilerplate_terms = boilerplate_terms or [
        "United Nations Office on Drugs and Crime",
        "United Nations",
        "UNODC",
    ]
    # Remove lines that match known boilerplate terms
    for term in boilerplate_terms:
        pattern = rf"^.*?{re.escape(term)}.*$"
        text = re.sub(pattern, "", text, flags=re.IGNORECASE | re.MULTILINE)

    # Remove identifier-like lines with many digits and underscores/hyphens
    text = re.sub(r"^.*?(?:[_-].*?){1,}.*\d{6,}.*$", "", text, flags=re.MULTILINE)
    return text


def extract_acronyms(text: str) -> Tuple[str, List[Dict[str, str]]]:
    if not text:
        return "", []
    entries: List[Dict[str, str]] = []
    cleaned_lines: List[str] = []
    pattern = re.compile(r"^\s*([A-Z][A-Z0-9]{1,9})\s*[-–:]+\s*(.+?)\s*$")
    for line in text.splitlines():
        m = pattern.match(line)
        if m:
            entries.append({"acronym": m.group(1), "definition": m.group(2)})
            continue
        cleaned_lines.append(line)
    cleaned = "\n".join(cleaned_lines)
    return cleaned, entries


def clean_text(
    text: str,
    company_keyword: str = "Kernellix",
    speakers: Optional[List[str]] = None,
    boilerplate_terms: Optional[List[str]] = None,
) -> str:
    """Apply the full cleaning pipeline to noisy PDF-extracted text."""
    if not text:
        return ""

    # Order matters: strip banners, normalize paragraphs, remove symbols, targeted fixes
    text = remove_headers_and_footers(text, company_keyword=company_keyword)
    text = remove_brochure_boilerplate(text, boilerplate_terms=boilerplate_terms)
    text = remove_dialogue_markers(text, speakers=speakers)
    text = remove_positional_descriptions(text)
    text = remove_slide_markers(text)
    text = normalize_paragraph_breaks(text)
    text = remove_special_characters(text)
    text = fix_ocr_artifacts(text)
    text = apply_targeted_phrase_fixes(text)
    text = remove_promotional_phrases(text)

    # Final whitespace collapse (without touching paragraph breaks)
    lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in text.splitlines()]
    # Drop empty lines that became blank due to removals, but keep paragraph structure
    lines_pruned: List[str] = []
    for ln in lines:
        if ln:
            lines_pruned.append(ln)
        else:
            # Keep a single empty line as paragraph break if previous line is non-empty
            if lines_pruned and lines_pruned[-1] != "":
                lines_pruned.append("")

    return "\n".join(lines_pruned).strip()


def extract_price_pairs(text: str) -> List[Dict[str, str]]:
    """Extract key-value service-price pairs from text.

    Heuristics:
    - Look for lines ending with a number or currency-formatted price
    - Allow optional currency symbols and thousand separators
    """
    if not text:
        return []

    results: List[Dict[str, str]] = []
    price_pattern = re.compile(
        r"^(?P<name>.*?)\s+(?:(?P<currency>USD|MMK|Ks|Kyat|SGD|EUR|USD\$)?\s*)?\$?(?P<price>\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+)(?:\s*(?P<unit>per\s+\w+|/\w+))?\s*$",
        re.IGNORECASE,
    )

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = price_pattern.match(line)
        if not match:
            continue

        name = re.sub(r"\s{2,}", " ", match.group("name")).strip("-: ")
        currency = match.group("currency") or ""
        price = match.group("price")
        unit = match.group("unit") or ""

        # Basic sanity: name should contain letters
        if not re.search(r"[A-Za-z]", name):
            continue

        results.append(
            {
                "service": name,
                "price": price,
                "currency": currency.upper() if currency else "",
                "unit": unit,
            }
        )

    return results


def run_cli(
    input_path: str,
    clean_output_path: Optional[str],
    prices_output_path: Optional[str],
    company_keyword: str,
    acronyms_output_path: Optional[str],
    speakers: List[str],
    boilerplate_terms: List[str],
) -> None:
    with open(input_path, "rt", encoding="utf-8") as f:
        raw_text = f.read()

    cleaned = clean_text(
        raw_text,
        company_keyword=company_keyword,
        speakers=speakers,
        boilerplate_terms=boilerplate_terms,
    )

    cleaned_no_acronyms = cleaned
    acronyms: List[Dict[str, str]] = []
    if acronyms_output_path:
        cleaned_no_acronyms, acronyms = extract_acronyms(cleaned)

    if clean_output_path:
        with open(clean_output_path, "wt", encoding="utf-8") as f:
            f.write(cleaned_no_acronyms)
        print(f"Cleaned text written to: {clean_output_path}")

    if prices_output_path:
        pairs = extract_price_pairs(cleaned_no_acronyms)
        with open(prices_output_path, "wt", encoding="utf-8") as f:
            json.dump(pairs, f, ensure_ascii=False, indent=2)
        print(f"Extracted {len(pairs)} service-price pairs to: {prices_output_path}")

    if acronyms_output_path and acronyms:
        with open(acronyms_output_path, "wt", encoding="utf-8") as f:
            json.dump(acronyms, f, ensure_ascii=False, indent=2)
        print(f"Extracted {len(acronyms)} acronyms to: {acronyms_output_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clean noisy PDF text and optionally extract price pairs."
    )
    parser.add_argument(
        "--input", required=True, help="Path to input text file (e.g., raw_text.txt)"
    )
    parser.add_argument(
        "--clean-output", default="cleaned_text.txt", help="Path to write cleaned text"
    )
    parser.add_argument(
        "--prices-output",
        default="prices.json",
        help="Path to write extracted service-price pairs as JSON (default: prices.json)",
    )
    parser.add_argument(
        "--acronyms-output",
        default="acronyms.json",
        help="Path to write extracted acronyms as JSON (default: acronyms.json)",
    )
    parser.add_argument(
        "--company",
        default="Kernellix",
        help="Company keyword to help remove banner/header lines",
    )
    parser.add_argument(
        "--speakers",
        default="You,Safety Engineer",
        help="Comma-separated speaker names to strip when found as 'Speaker: text'",
    )
    parser.add_argument(
        "--boilerplate",
        default="United Nations,UNODC",
        help="Comma-separated boilerplate terms to remove from header/footer lines",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_cli(
        input_path=args.input,
        clean_output_path=args.clean_output,
        prices_output_path=args.prices_output or None,
        company_keyword=args.company,
        acronyms_output_path=args.acronyms_output or None,
        speakers=[s.strip() for s in args.speakers.split(",") if s.strip()],
        boilerplate_terms=[t.strip() for t in args.boilerplate.split(",") if t.strip()],
    )
