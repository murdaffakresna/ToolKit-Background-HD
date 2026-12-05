# Background & Full HD Toolkit

Toolkit lokal untuk menghapus background gambar, meninjau hasil, mengoreksi bagian yang terlewat dengan kuas, dan menyiapkan PNG Full HD.

## Persyaratan Python

Repo ini khusus untuk **Python 3.12** (>=3.12,<3.13). Python 3.15 dan versi lain tidak didukung untuk menjalankan toolkit ini.

## Menjalankan dari GitHub

1. Install **Python 3.12** untuk Windows.
2. Unduh repo ini atau clone dengan Git.
3. Klik dua kali Start-App.bat. Pada pemakaian pertama, launcher membuat virtual environment Python 3.12 dan memasang dependensi.
4. Jendela terminal harus tetap terbuka. Browser akan menuju http://127.0.0.1:8765.

Koneksi internet diperlukan untuk pemasangan dependensi dan unduhan model pertama. Runtime Python portabel dan file model AI besar tidak disertakan di repo; launcher menggunakan Python 3.12 yang terpasang di komputer.

## Menggunakan aplikasi

1. Pilih satu atau beberapa gambar, atau centang opsi folder untuk memilih semua gambar di folder.
2. Pilih orientasi kanvas, posisi aset, serta latar transparan, putih, atau hitam.
3. Tekan **Hapus Background & Tampilkan Preview**.
4. Tinjau hasil pada pola kotak-kotak. Gunakan **Hapus sisa** untuk membuang background yang tertinggal atau **Pulihkan subjek** untuk mengembalikan bagian subjek yang ikut terhapus. Sesuaikan ukuran kuas; **Reset gambar ini** mengembalikan hasil awal untuk gambar terpilih.
5. Tekan **Simpan PNG & Full HD ke D:**. PNG transparan resolusi asli, PNG Full HD, dan ZIP disimpan di subfolder baru D:\BackgroundToolkit\hasil.

Landscape memakai kanvas 1920 × 1080 dan portrait 1080 × 1920. Gambar kecil tidak diperbesar agar tidak tampak pecah. Model disimpan di D:\BackgroundToolkit\model-cache.

## Isi repo

- app.py — aplikasi browser lokal dan pemrosesan gambar.
- toolkit.py — antarmuka perintah alternatif.
- requirements.txt — dependensi Python.
- pyproject.toml — menetapkan rentang versi Python 3.12.
- Start-App.bat — setup environment dan launcher Windows.
