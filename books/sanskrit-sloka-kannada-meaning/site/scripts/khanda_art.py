"""Artwork for canonical Kannada contents pages only, never the readers."""
from html import escape

ALT = (
    'ಸಿಂಹವನ್ನೇರಿದ ವಕ್ರತುಂಡ ಮತ್ತು ವಂದಿಸುತ್ತಿರುವ ಋಷಿಗಳು',
    'ಒಂದೇ ಪೂರ್ಣ ದಂತವಿರುವ ಏಕದಂತನ ಬಳಿಗೆ ಮದಾಸುರನು ಬರುವ ದೃಶ್ಯ',
    'ಮಹೋದರನ ಮುಂದೆ ಕೈಮುಗಿದು ನಿಂತಿರುವ ಮೋಹಾಸುರ ಮತ್ತು ಋಷಿಗಳು',
    'ಗಜಾನನನ ಮುಂದೆ ಚತುರ್ಥಿಯ ಪೂಜಾರ್ಪಣೆ ಸಲ್ಲಿಸುತ್ತಿರುವ ಭಕ್ತರು',
    'ನದಿಯ ತೀರದಲ್ಲಿ ಲಂಬೋದರನ ಎದುರು ಮಂಡಿಯೂರಿರುವ ಕ್ರೋಧಾಸುರ',
    'ನವಿಲನ್ನೇರಿದ ವಿಕಟ ಮತ್ತು ಕಣಿವೆಯಲ್ಲಿ ನೆರೆದ ಭಕ್ತರು',
    'ಶೇಷನ ಸುರುಳಿಯ ಮೇಲೆ ಕುಳಿತ ವಿಘ್ನರಾಜನನ್ನು ವಂದಿಸುತ್ತಿರುವ ಮಮಾಸುರ',
    'ಧೂಮ್ರವರ್ಣನ ಸಮೀಪ ಮೂಷಕ ಮತ್ತು ಕೈಮುಗಿದು ನಿಂತಿರುವ ಅಭಿಮಾನಾಸುರ',
    'ನೀರಿನ ಬಳಿಯ ಆಶ್ರಮದಲ್ಲಿ ದಕ್ಷನಿಗೆ ಉಪದೇಶಿಸುತ್ತಿರುವ ಮಹರ್ಷಿ ಮುದ್ಗಲರು',
)


def image(site, assets, khanda):
    # Authoring and publishing share the 3:2 artwork canvas.
    filename = f'khanda-art/khanda-{khanda}.jpg'
    path = site / 'redesign/static' / filename
    # JPEG SOF stores intrinsic dimensions; stdlib only on the build machine.
    with path.open('rb') as jpeg:
        assert jpeg.read(2) == b'\xff\xd8', filename
        while jpeg.read(1) == b'\xff':
            marker = jpeg.read(1)
            while marker == b'\xff':
                marker = jpeg.read(1)
            if marker in (b'\xc0', b'\xc1', b'\xc2', b'\xc3'):
                jpeg.read(3)
                height = int.from_bytes(jpeg.read(2), 'big')
                width = int.from_bytes(jpeg.read(2), 'big')
                break
            size = int.from_bytes(jpeg.read(2), 'big')
            if size < 2 or marker in (b'\xda', b'\xd9'):
                raise ValueError(f'Invalid Khanda JPEG: {filename}')
            jpeg.seek(size - 2, 1)
        else:
            raise ValueError(f'Invalid Khanda JPEG: {filename}')
    assert height > 0 and width * 2 == height * 3, (filename, width, height)
    return (f'<img class="khanda-art" src="{assets}{filename}" width="{width}" height="{height}" '
            f'alt="{escape(ALT[khanda-1], quote=True)}" decoding="async">')
