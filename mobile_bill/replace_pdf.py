import pymupdf as fitz
import json
import argparse
import os
from datetime import datetime


def generate_output_filename(replacements):
    """
    Uses the 2nd replacement value (date) from JSON.
    Example:
    01/08/2026 -> Aug2026_Mobile_bill.pdf
    """

    values = list(replacements.values())

    if len(values) < 2:
        return "updated.pdf"

    date_str = values[1]

    try:
        dt = datetime.strptime(date_str, "%d/%m/%Y")
        return dt.strftime("%b%Y_Mobile_bill.pdf")
    except Exception:
        return "updated.pdf"


def get_font_properties(page, rect):
    """
    Extract font size and font family from matching text span.
    """

    font_size = 10
    font_name = "helv"

    try:
        text_dict = page.get_text("dict")

        for block in text_dict["blocks"]:

            if "lines" not in block:
                continue

            for line in block["lines"]:

                for span in line["spans"]:

                    span_rect = fitz.Rect(span["bbox"])

                    if span_rect.intersects(rect):

                        font_size = span["size"]

                        font = span["font"].lower()

                        if "courier" in font:
                            font_name = "cour"

                        elif "times" in font:
                            font_name = "tiro"

                        else:
                            font_name = "helv"

                        return font_size, font_name

    except Exception:
        pass

    return font_size, font_name


def replace_text_in_pdf(input_pdf, output_pdf, replacements):

    pdf = fitz.open(input_pdf)

    for page in pdf:

        for old_text, new_text in replacements.items():

            instances = page.search_for(old_text)

            if not instances:
                continue

            font_info = []

            for inst in instances:

                font_size, font_name = get_font_properties(
                    page,
                    inst
                )

                font_info.append(
                    (
                        inst,
                        font_size,
                        font_name
                    )
                )

            # redact old text
            for inst in instances:

                page.add_redact_annot(
                    inst,
                    fill=(1, 1, 1)
                )

            page.apply_redactions()

            # write replacement text
            for inst, font_size, font_name in font_info:

                page.insert_text(
                    (
                        inst.x0,
                        inst.y1 - 2
                    ),
                    str(new_text),
                    fontsize=font_size,
                    fontname=font_name,
                    color=(0, 0, 0)
                )

            print(
                f"Replaced: {old_text} -> {new_text}"
            )

    pdf.save(
        output_pdf,
        garbage=4,
        clean=True,
        deflate=True,
        deflate_images=True,
        deflate_fonts=True,
        use_objstms=1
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

    with open(
        args.json,
        "r",
        encoding="utf-8"
    ) as f:

        replacements = json.load(f)

    # Sort by longest key first
    replacements = dict(
        sorted(
            replacements.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
    )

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

    original_size = (
        os.path.getsize(args.input)
        / 1024
    )

    output_size = (
        os.path.getsize(output_pdf)
        / 1024
    )

    print("\n----- FILE SIZE -----")

    print(
        f"Input PDF : {original_size:.2f} KB"
    )

    print(
        f"Output PDF: {output_size:.2f} KB"
    )

    if original_size > 0:

        reduction = (
            (
                original_size
                - output_size
            )
            / original_size
        ) * 100

        print(
            f"Reduction: {reduction:.2f}%"
        )


if __name__ == "__main__":
    main()