import pymupdf as fitz
import json
import argparse
import os
from datetime import datetime


def generate_output_filename(replacements):
    """
    Uses the 2nd replacement value (date) from JSON
    Example:
    01/08/2026 -> Aug2026_broadbandbill.pdf
    """

    values = list(replacements.values())

    if len(values) < 2:
        return "updated.pdf"

    date_str = values[1]

    try:
        dt = datetime.strptime(date_str, "%d/%m/%Y")
        return dt.strftime("%b%Y_broadbandbill.pdf")
    except Exception:
        return "updated.pdf"


def replace_text_in_pdf(input_pdf, output_pdf, replacements):

    pdf = fitz.open(input_pdf)

    for page in pdf:

        for old_text, new_text in replacements.items():

            instances = page.search_for(old_text)

            if not instances:
                continue

            # Add redaction areas
            for inst in instances:
                page.add_redact_annot(
                    inst,
                    fill=(1, 1, 1)
                )

            # Apply redactions
            page.apply_redactions()

            # Insert replacement text
            for inst in instances:
                page.insert_text(
                    (inst.x0, inst.y1 - 2),
                    str(new_text),
                    fontsize=10,
                    color=(0, 0, 0)
                )

            print(f"Replaced: {old_text} -> {new_text}")

    # PDF optimization / compression
    pdf.save(
        output_pdf,
        garbage=4,          # Remove unused objects
        clean=True,         # Clean content streams
        deflate=True,       # Compress streams
        deflate_images=True,
        deflate_fonts=True,
        use_objstms=1       # Object stream compression
    )

    pdf.close()

    print(f"\nSaved: {output_pdf}")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Input PDF"
    )

    parser.add_argument(
        "-j",
        "--json",
        required=True,
        help="JSON Replacement File"
    )

    args = parser.parse_args()

    with open(args.json, "r", encoding="utf-8") as f:
        replacements = json.load(f)

    output_filename = generate_output_filename(
        replacements
    )

    output_folder = "output"
    os.makedirs(
        output_folder,
        exist_ok=True
    )

    output_pdf = os.path.join(
        output_folder,
        output_filename
    )

    replace_text_in_pdf(
        args.input,
        output_pdf,
        replacements
    )

    # Size statistics
    original_size = os.path.getsize(args.input) / 1024
    output_size = os.path.getsize(output_pdf) / 1024

    print("\n----- FILE SIZE -----")
    print(f"Input PDF : {original_size:.2f} KB")
    print(f"Output PDF: {output_size:.2f} KB")

    if original_size > 0:
        reduction = (
            (original_size - output_size)
            / original_size
        ) * 100

        print(
            f"Reduction: {reduction:.2f}%"
        )


if __name__ == "__main__":
    main()