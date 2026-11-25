import cloudinary
import cloudinary.uploader
import os

Cloud_Name ="dvcdwvou"
Api_Key="141668133722724"
Secret_Key="9UdgSy0AHpB00B2yYRI0fbQR2R0"

# connect to cloudinary
cloudinary.config(
    cloud_Name=Cloud_Name,
    api_key =Api_Key,
    api_secret=Secret_Key
)
print("cloudinary configaration successful")

def upload_pdf(pdf_file):
    try:
        file_path = f"receipts/{pdf_file}.pdf"
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Receipt not found: {file_path}")
        # Upload PDF
        upload = cloudinary.uploader.upload(
            file_path,
            resource_type="raw"
        )
        receipt_url = upload["secure_url"]

        print("Successful Cloudinary upload")
        print(receipt_url)
        return receipt_url

    except Exception as e:
        print(f"Upload failed: {e}")
        return None
