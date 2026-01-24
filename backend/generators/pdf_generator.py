from fpdf import FPDF
import os

def generate_pdf(text: str, filename: str = "summary.pdf"):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    for line in text.split("\n"):
        pdf.multi_cell(0, 8, line)

    output_path = os.path.join("outputs", filename)
    os.makedirs("outputs", exist_ok=True)
    pdf.output(output_path)

    return output_path
