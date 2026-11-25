from fpdf import FPDF
from cloudinary_service import upload_pdf
def create_pdf(payment_data,trans_code):
    pdf=FPDF
    pdf.add_page()
    pdf.set_font("Arial",size=12)
    pdf.multi_cell(200,10,txt=payment_data,align="C")
    pdf.output(f"receipts/{trans_code}.pdf")
    print("This is create pdf..................")
    # uploading pdf cloudinary.
    upload_pdf(trans_code)
    return f"receipts/{trans_code}"