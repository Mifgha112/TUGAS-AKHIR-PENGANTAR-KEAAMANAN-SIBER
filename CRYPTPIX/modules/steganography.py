from PIL import Image
import struct

HEADER = b"CPX1"

class SteganographyError(Exception):
    pass

def encode_text(input_path: str, text: str, output_path: str):
    try:
        image = Image.open(input_path).convert("RGB")
    except Exception:
        raise SteganographyError("Gambar tidak dapat dibaca.")
    data = text.encode("utf-8")
    payload = HEADER + struct.pack(">I", len(data)) + data
    bits = ''.join(f'{byte:08b}' for byte in payload)
    pixels = list(image.getdata())
    capacity = len(pixels) * 3
    if len(bits) > capacity:
        raise SteganographyError("Kapasitas gambar tidak cukup. Gunakan gambar PNG dengan resolusi lebih besar.")
    out = []
    bit_index = 0
    for pixel in pixels:
        channels = list(pixel)
        for channel_index in range(3):
            if bit_index < len(bits):
                channels[channel_index] = (channels[channel_index] & 0xFE) | int(bits[bit_index])
                bit_index += 1
        out.append(tuple(channels))
    image.putdata(out)
    image.save(output_path, format="PNG")

def decode_text(image_path: str) -> str:
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception:
        raise SteganographyError("Gambar tidak dapat dibaca.")
    bits = ''.join(str(channel & 1) for pixel in image.getdata() for channel in pixel)
    if len(bits) < 64:
        raise SteganographyError("Tidak ditemukan data CRYPTPIX.")
    header = bytes(int(bits[i:i+8], 2) for i in range(0, 32, 8))
    if header != HEADER:
        raise SteganographyError("Tidak ditemukan pesan tersembunyi CRYPTPIX.")
    length = int(bits[32:64], 2)
    end = 64 + length * 8
    if end > len(bits):
        raise SteganographyError("Data pesan tidak lengkap atau gambar rusak.")
    raw = bytes(int(bits[i:i+8], 2) for i in range(64, end, 8))
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise SteganographyError("Isi pesan tidak valid.")
