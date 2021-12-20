import pdfkit
import datetime
from udf.html_file import *

WKHTMLTOPDF_PATH = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"

pdfkit.configuration(wkhtmltopdf=WKHTMLTOPDF_PATH)


def generatepdf(data):
    user_id = data.get("user_id")
    file_data = data.get("file_data")
    file_title = data.get("file_title")
    file_head = data.get("file_head")
    title = f"<h1>{file_title}</h1>"
    html =transaction_html(file_data)
    head = f'<tr><th width="40%">{file_head[0]}</th><th width="20%">{file_head[1]}' \
           f'</th><th width="20%">{file_head[2]}</th><th width="9%">{file_head[3]}</th><th width="10%">{file_head[4]}</th></tr>'
    html_final = f"{title} <table border = '1'><thead>{head} </thead><tbody> { html}</tbody></table>"
    file_name = f"media/pdf/{user_id}-{datetime.datetime.now().date()}.pdf"
    pdfkit.from_string(html_final, f"{file_name}")
    return file_name



















