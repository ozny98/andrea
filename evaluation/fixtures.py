"""Original, synthetic teaching fixtures. No external files or fonts are used."""
from pathlib import Path
import zlib


def pdf(objects):
    out = bytearray(b'%PDF-1.4\n')
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n')
    xref = len(out)
    out.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        out.extend(f'{offset:010d} 00000 n \n'.encode())
    out.extend(f'trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return bytes(out)


def stream(data, extras=b''):
    return b'<< /Length ' + str(len(data)).encode() + b' ' + extras + b' >>\nstream\n' + data + b'\nendstream'


def text_pdf(lines):
    # Each entry has explicit coordinates; the table uses columns, not delimiters.
    content = b'\n'.join(f'BT /F1 14 Tf {x} {y} Td ({text}) Tj ET'.encode('ascii') for x, y, text in lines)
    return pdf([b'<< /Type /Catalog /Pages 2 0 R >>',
                b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
                b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
                b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', stream(content)])


# Five-by-seven bitmap alphabet; the PDF contains only pixels and no text layer.
FONT = {
    'H':['10001','10001','10001','11111','10001','10001','10001'],
    'A':['01110','10001','10001','11111','10001','10001','10001'],
    'L':['10000','10000','10000','10000','10000','10000','11111'],
    'F':['11111','10000','10000','11110','10000','10000','10000'],
    'I':['11111','00100','00100','00100','00100','00100','11111'],
    'S':['01111','10000','10000','01110','00001','00001','11110'],
    '1':['00100','01100','00100','00100','00100','00100','01110'],
    '/':['00001','00010','00010','00100','01000','01000','10000'],
    '2':['01110','10001','00001','00010','00100','01000','11111'],
    ' ':['00000']*7,
}


def scan_pdf():
    text = 'HALF IS 1/2'
    scale = 4
    width, height = len(text)*6*scale, 9*scale
    pixels = bytearray([255] * (width*height))
    for n, char in enumerate(text):
        for y, row in enumerate(FONT[char]):
            for x, bit in enumerate(row):
                if bit == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            pixels[(y*scale+dy+scale)*width+(n*6+x)*scale+dx] = 0
    data = zlib.compress(bytes(pixels), 9)
    image = stream(data, f'/Type /XObject /Subtype /Image /Width {width} /Height {height} /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode'.encode())
    content = b'q 500 0 0 75 40 650 cm /Im0 Do Q'
    return pdf([b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
                b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>', image, stream(content)])


def write_sources(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        'equations.pdf': text_pdf([(45,730,'Equivalent fractions have the same value.'),
                                   (45,700,'For example, 1/2 = 2/4.'),
                                   (45,670,'Multiply numerator and denominator by the same nonzero number.')]),
        'table.pdf': text_pdf([(45,730,'Fraction table: equal values.'), (45,700,'Fraction'), (230,700,'Decimal'),
                               (45,670,'1/2'), (230,670,'0.5'), (45,640,'1/4'), (230,640,'0.25')]),
        'scan.pdf': scan_pdf(),
        'language.txt': 'In Spanish, hola means hello. Gracias means thank you.\n',
        'overlap.txt': 'Equivalent fractions represent the same portion. One half equals two quarters: 1/2 = 2/4.\n',
    }
    for name, data in files.items():
        (directory / name).write_bytes(data.encode() if isinstance(data, str) else data)
    return sorted(files)
