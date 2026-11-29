"""Small OOXML helpers for the equipment spreadsheet template and exports."""
from io import BytesIO
import re
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, BadZipFile
from xml.etree import ElementTree as ET


MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("", MAIN_NS)
ET.register_namespace("r", REL_NS)


def _column_name(index):
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def build_xlsx(sheets):
    """Build a minimal valid XLSX workbook. `sheets` is [(name, rows), ...]."""
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
''' + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets) + 1)) + "</Types>")
        archive.writestr("_rels/.rels", '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>''')
        workbook = ET.Element(f"{{{MAIN_NS}}}workbook")
        book_sheets = ET.SubElement(workbook, f"{{{MAIN_NS}}}sheets")
        relationships = ET.Element(f"{{{PKG_REL_NS}}}Relationships")
        for index, (name, _) in enumerate(sheets, start=1):
            ET.SubElement(book_sheets, f"{{{MAIN_NS}}}sheet", {"name": name[:31], "sheetId": str(index), f"{{{REL_NS}}}id": f"rId{index}"})
            ET.SubElement(relationships, f"{{{PKG_REL_NS}}}Relationship", {"Id": f"rId{index}", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet", "Target": f"worksheets/sheet{index}.xml"})
        ET.SubElement(relationships, f"{{{PKG_REL_NS}}}Relationship", {"Id": f"rId{len(sheets) + 1}", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "Target": "styles.xml"})
        archive.writestr("xl/workbook.xml", ET.tostring(workbook, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/_rels/workbook.xml.rels", ET.tostring(relationships, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/styles.xml", f'''<?xml version="1.0" encoding="UTF-8"?>
<styleSheet xmlns="{MAIN_NS}"><numFmts count="1"><numFmt numFmtId="164" formatCode="@"/></numFmts>
<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
<fills count="1"><fill><patternFill patternType="none"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>''')
        for index, (_, rows) in enumerate(sheets, start=1):
            root = ET.Element(f"{{{MAIN_NS}}}worksheet")
            columns = ET.SubElement(root, f"{{{MAIN_NS}}}cols")
            ET.SubElement(columns, f"{{{MAIN_NS}}}col", {"min": "1", "max": "64", "width": "22", "customWidth": "1", "style": "1"})
            data = ET.SubElement(root, f"{{{MAIN_NS}}}sheetData")
            for row_index, values in enumerate(rows, start=1):
                row = ET.SubElement(data, f"{{{MAIN_NS}}}row", {"r": str(row_index)})
                for col_index, value in enumerate(values, start=1):
                    if value is None:
                        continue
                    cell = ET.SubElement(row, f"{{{MAIN_NS}}}c", {"r": f"{_column_name(col_index)}{row_index}", "t": "inlineStr", "s": "1"})
                    inline = ET.SubElement(cell, f"{{{MAIN_NS}}}is")
                    text = ET.SubElement(inline, f"{{{MAIN_NS}}}t", {"{http://www.w3.org/XML/1998/namespace}space": "preserve"})
                    text.text = str(value)
            archive.writestr(f"xl/worksheets/sheet{index}.xml", ET.tostring(root, encoding="utf-8", xml_declaration=True))
    return output.getvalue()


def _column_index(cell_ref):
    letters = re.match(r"([A-Z]+)", cell_ref or "")
    if not letters:
        return 0
    index = 0
    for char in letters.group(1):
        index = index * 26 + ord(char) - 64
    return index - 1


def read_first_sheet(upload):
    """Read cell values from the first worksheet without extracting the ZIP."""
    if upload.size > 5 * 1024 * 1024:
        raise ValueError("Tệp vượt quá giới hạn 5 MB.")
    try:
        with ZipFile(upload) as archive:
            if sum(info.file_size for info in archive.infolist()) > 20 * 1024 * 1024:
                raise ValueError("Nội dung giải nén vượt giới hạn an toàn.")
            workbook = ET.fromstring(archive.read("xl/workbook.xml"))
            sheet = workbook.find(f".//{{{MAIN_NS}}}sheet")
            if sheet is None:
                raise ValueError("Tệp Excel không có trang tính.")
            rel_id = sheet.attrib.get(f"{{{REL_NS}}}id")
            rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
            relation = next((item for item in rels.findall(f"{{{PKG_REL_NS}}}Relationship") if item.attrib.get("Id") == rel_id), None)
            if relation is None:
                raise ValueError("Không đọc được trang tính đầu tiên.")
            target = relation.attrib["Target"].lstrip("/")
            sheet_path = target if target.startswith("xl/") else f"xl/{target}"
            shared = []
            if "xl/sharedStrings.xml" in archive.namelist():
                strings = ET.fromstring(archive.read("xl/sharedStrings.xml"))
                shared = ["".join(part.text or "" for part in item.iter(f"{{{MAIN_NS}}}t")) for item in strings.findall(f"{{{MAIN_NS}}}si")]
            sheet_xml = ET.fromstring(archive.read(sheet_path))
            rows = []
            for row in sheet_xml.findall(f".//{{{MAIN_NS}}}sheetData/{{{MAIN_NS}}}row"):
                values = []
                for cell in row.findall(f"{{{MAIN_NS}}}c"):
                    column = _column_index(cell.attrib.get("r"))
                    while len(values) <= column:
                        values.append("")
                    cell_type = cell.attrib.get("t")
                    if cell_type == "inlineStr":
                        value = "".join(part.text or "" for part in cell.iter(f"{{{MAIN_NS}}}t"))
                    else:
                        value_node = cell.find(f"{{{MAIN_NS}}}v")
                        value = value_node.text or "" if value_node is not None else ""
                        if cell_type == "s" and value:
                            value = shared[int(value)]
                    values[column] = value
                rows.append(values)
            return rows
    except (BadZipFile, KeyError, ET.ParseError, IndexError, ValueError, RuntimeError) as error:
        if isinstance(error, ValueError) and str(error):
            raise
        raise ValueError("Tệp Excel bị lỗi hoặc không đúng định dạng .xlsx.") from error
