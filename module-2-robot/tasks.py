import ssl
import urllib3
from urllib3.exceptions import InsecureRequestWarning
from robocorp.tasks import task
from robocorp import browser
from RPA.Tables import Tables
from RPA.PDF import PDF
from zipfile import ZipFile
import os


@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(slowmo=50)
    open_robot_order_website()
    orders = get_orders()
    for order in orders:
        close_annoying_modal()
        fill_the_form(order)
        check_for_errors()
        screenshot_robot(order["Order number"])
        store_receipts_as_pdf(order["Order number"])
        embed_screenshot_to_receipt(f"receipts/robot_{order['Order number']}.png", f"receipts/receipt_{order['Order number']}.pdf")

        order_another_robot()
    
    archive_receipts()

    

def open_robot_order_website():
    """Opens the RobotSpareBin Industries Inc. website."""
    browser.goto("https://robotsparebinindustries.com/#/robot-order")


def get_orders():
    """Download the CSV file with the orders and return them as a table."""
    urllib3.disable_warnings(InsecureRequestWarning)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    http = urllib3.PoolManager(ssl_context=context)
    response = http.request(
        "GET",
        "https://robotsparebinindustries.com/orders.csv",
        timeout=urllib3.util.Timeout(connect=10.0, read=30.0),
        preload_content=False,
    )

    if response.status != 200:
        raise RuntimeError(f"Failed to download orders.csv: {response.status}")

    with open("orders.csv", "wb") as output_file:
        output_file.write(response.data)

    response.release_conn()

    tables = Tables()
    return tables.read_table_from_csv("orders.csv", header=True)


def order_another_robot():
    """Clicks the 'Order another robot' button after an order is submitted."""
    page = browser.page()
    page.click("#order-another")


def close_annoying_modal():
    """Closes the annoying modal that appears on the website."""
    page = browser.page()
    page.click("button:text('OK')")


def fill_the_form(order):
    """Fills the order form with the data from the CSV file."""
    page = browser.page()
    page.select_option("#head", str(order["Head"]))
    page.click(f"#id-body-{order['Body']}")
    page.fill("input[placeholder='Enter the part number for the legs']", str(order["Legs"]))
    page.fill("#address", order["Address"])
    page.click("#order")

def check_for_errors():
    """Keeps clicking the order button until the order succeeds."""
    page = browser.page()
    while page.is_visible("#order"):
        page.click("#order")

def store_receipts_as_pdf(order_number):
    """Saves the order HTML receipt as a PDF file"""
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()
    pdf = PDF()
    pdf.html_to_pdf(receipt_html, f"receipts/receipt_{order_number}.pdf")

def screenshot_robot(order_number):
    """Saves the screenshot of the ordered robot preview image."""
    page = browser.page()
    page.screenshot(path=f"receipts/robot_{order_number}.png", clip=page.locator("#robot-preview-image").bounding_box())

def archive_receipts():
    """Creates ZIP archive of the receipt pdfs"""
    for order in get_orders():
        with ZipFile(f"receipts/order_{order['Order number']}.zip", "w") as zip_file:
            zip_file.write(f"receipts/receipt_{order['Order number']}.pdf")

def embed_screenshot_to_receipt(screenshot_path, receipt_pdf_path):
    """Embeds the screenshot of the robot to the PDF receipt."""
    pdf = PDF()
    pdf.add_files_to_pdf(
        files=[receipt_pdf_path, screenshot_path],
        target_document=receipt_pdf_path
    )