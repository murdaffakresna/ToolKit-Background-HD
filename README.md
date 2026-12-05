# Background & Full HD Toolkit

Toolkit untuk menghapus background, melihat preview, memperbaiki bagian yang terlewat dengan kuas, dan membuat PNG dengan kanvas transparan.

## Ukuran hasil

Pilih Full HD (1920 × 1080), 2K QHD (2560 × 1440), atau 4K UHD (3840 × 2160), lalu pilih orientasi landscape atau portrait. Kanvas selalu transparan; pilihan warna latar sudah dihapus. PNG transparan resolusi asli juga disertakan. Gambar kecil tidak diperbesar agar tidak pecah.

## Deploy ke Render

Repo ini memiliki render.yaml untuk membuat Python web service. Di Render, pilih **New > Web Service**, hubungkan repo ini, lalu gunakan:

- Build Command: `pip install -r requirements.txt`
- Start Command: `python app.py`
- Root Directory: kosongkan

Repo menetapkan Python 3.12. Render memberikan PORT otomatis. Di website, gambar dikirim ke server untuk diproses dan ZIP hasil diunduh ke perangkat. Render Free memiliki RAM terbatas; proses gambar besar dapat lambat atau gagal karena kehabisan memori.

## Menjalankan lokal di Windows

1. Klik dua kali `Start-App.bat`.
2. Saat pertama kali dijalankan, launcher menyiapkan Python 3.12 portable dan memasang dependensi. Pastikan komputer terhubung ke internet; proses pertama dapat memakan waktu.
3. Biarkan jendela PowerShell tetap terbuka. Aplikasi membuka `http://127.0.0.1:8765`; jika browser tidak terbuka otomatis, masukkan alamat itu secara manual.

Di Windows, hasil disimpan di `D:\BackgroundToolkit\hasil` dan model ada di `D:\BackgroundToolkit\model-cache`.

## Menggunakan aplikasi

1. Pilih satu atau beberapa gambar.
2. Pilih resolusi hasil, orientasi, dan posisi objek.
3. Tekan **Hapus Background & Tampilkan Preview**.
4. Gunakan **Hapus sisa** untuk menghapus background yang tertinggal, atau **Pulihkan subjek** untuk mengembalikan bagian yang ikut terhapus. Atur ukuran kuas atau tekan **Reset gambar ini**.
5. Tekan **Simpan PNG & Kanvas Transparan** untuk menyimpan/mengunduh PNG transparan dan ZIP sesuai resolusi pilihan.

## Antarmuka perintah

Contoh: `python toolkit.py foto.png --resolution 2k --orientation landscape`

Pilihan resolusi: `fhd`, `2k`, `4k`. Pilihan orientasi: `landscape`, `portrait`.

