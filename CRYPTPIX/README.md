# CRYPTPIX — Secure Image Messaging

Aplikasi web lokal untuk demonstrasi keamanan pesan dengan AES-256-GCM dan steganografi LSB.

## Fitur
- Registrasi dan login pengguna.
- Password akun di-hash menggunakan Werkzeug.
- Enkripsi pesan dengan AES-256-GCM.
- Kunci AES diturunkan dari password menggunakan Scrypt dan salt acak.
- Penyisipan/ekstraksi ciphertext menggunakan LSB.
- Riwayat encode dan decode per pengguna.
- Antarmuka hijau sage dan putih susu.

## Persyaratan
- Windows 10/11
- Python 3.10 atau lebih baru
- Koneksi internet saat instalasi pertama untuk mengunduh dependensi

## Menjalankan di Windows
1. Ekstrak ZIP ke folder yang mudah ditemukan.
2. Pastikan Python sudah terpasang dan perintah `py --version` berjalan.
3. Klik dua kali `run.bat`.
4. Tunggu instalasi dependensi selesai.
5. Buka `http://127.0.0.1:5000` di browser.
6. Pilih **Daftar sekarang**, buat akun, lalu login.

Alternatif melalui terminal:
```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Cara menggunakan
### Encode
1. Login dan buka menu **Encode pesan**.
2. Pilih gambar PNG.
3. Masukkan pesan rahasia dan password enkripsi.
4. Klik **Enkripsi & sisipkan pesan**.
5. Unduh file PNG hasilnya.

### Decode
1. Buka menu **Decode pesan**.
2. Unggah file PNG hasil encode asli.
3. Masukkan password yang sama.
4. Klik **Ekstrak & dekripsi pesan**.

## Catatan teknis dan batasan
- Input gambar sengaja dibatasi ke PNG. Jangan mengubah ukuran, mengompres, mengedit, atau mengirimnya melalui layanan yang mengoptimalkan gambar. Perubahan piksel dapat merusak bit LSB.
- Gambar harus memiliki kapasitas piksel yang cukup untuk menampung ciphertext. Pesan yang lebih panjang memerlukan gambar beresolusi lebih besar.
- File hasil encode disimpan di folder `uploads/` dan bisa diunduh saat pengguna login.
- Database SQLite dibuat otomatis di `database/cryptpix.db`.
- Ini adalah prototipe akademik untuk dijalankan secara lokal, bukan layanan produksi. Sebelum deployment publik, ganti `SECRET_KEY`, nonaktifkan debug, tambahkan proteksi CSRF, pembatasan percobaan login, validasi operasional tambahan, dan kebijakan penyimpanan/penghapusan file.
- Jangan gunakan data pribadi atau rahasia sungguhan untuk demonstrasi kelas.

## Struktur
```text
CRYPTPIX/
├── app.py
├── config.py (tidak diperlukan pada versi ini)
├── database/
├── modules/
│   ├── encryption.py
│   └── steganography.py
├── templates/
├── static/css/style.css
├── uploads/
├── requirements.txt
└── run.bat
```
