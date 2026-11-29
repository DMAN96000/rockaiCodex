"""Convert the fixture's single-sheet inline-text .xlsx template to CSV."""
import csv
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from reviewer import HEADERS

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def convert(workbook, output):
    with ZipFile(workbook) as archive:
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        book = ET.fromstring(archive.read("xl/workbook.xml"))
    if len(book.findall(".//m:sheet", NS)) != 1:
        raise ValueError("Expected one sheet")
    writer = csv.writer(output)
    for index, row in enumerate(sheet.findall("m:sheetData/m:row", NS)):
        number = int(row.attrib["r"])
        values = [""] * (len(HEADERS) - 1)
        for cell in row.findall("m:c", NS):
            column = cell.attrib["r"][:-len(str(number))]
            if column not in list("ABCDE") or cell.get("t") != "inlineStr":
                raise ValueError("Expected fixed A:E inline-text cells")
            values[ord(column) - ord("A")] = cell.findtext("m:is/m:t", "", NS)
        if index == 0:
            if number != 1 or values != HEADERS[1:]:
                raise ValueError("Unexpected Excel headers")
            writer.writerow(HEADERS)
        elif any(values):
            writer.writerow([number, *values])
