# Background & Full HD Toolkit

Toolkit untuk menghapus background, melihat preview, memperbaiki bagian yang terlewat dengan kuas, dan membuat aset PNG Full HD.

## Deploy ke Render

Repo ini sudah memiliki `render.yaml` untuk membuat Python web service. Di Render, pilih **New > Blueprint**, hubungkan repo GitHub ini, lalu deploy Blueprint.

Konfigurasi menggunakan Python 3.12, `PORT` dari Render, bind ke `0.0.0.0`, dan health check `/healthz`. Model online memakai `u2netp` yang lebih ringan; pemrosesan gambar dibatasi 20 MB per request.

Aplikasi web mengirim gambar ke server Render untuk diproses. Hasil ZIP dikirim kembali sebagai unduhan dan tidak disimpan sebagai file hasil di server. Model disimpan di filesystem sementara, jadi Render dapat mengunduh ulang model setelah restart. Render Free dapat sleep ketika tidak aktif dan cold start dapat memakan waktu; RAM 512 MB pada paket Free mungkin terbatas untuk inferensi gambar.

## Menjalankan lokal di Windows

1. Pasang Python 3.12.
2. Klik dua kali `Start-App.bat`.
3. Biarkan terminal tetap terbuka. Browser membuka `http://127.0.0.1:8765`.

Di Windows, hasil tetap disimpan di `D:\BackgroundToolkit\hasil`.

## Menggunakan aplikasi

1. Pilih satu atau beberapa gambar.
2. Pilih orientasi kanvas, posisi aset, dan latar transparan, putih, atau hitam.
3. Tekan **Hapus Background & Tampilkan Preview**.
4. Gunakan **Hapus sisa** untuk menghapus background tertinggal atau **Pulihkan subjek** untuk mengembalikan bagian yang ikut terhapus. Atur ukuran kuas atau tekan **Reset gambar ini**.
5. Tekan **Simpan PNG & Full HD**. ZIP berisi PNG transparan resolusi asli dan PNG Full HD.

Kanvas landscape berukuran 1920 × 1080; portrait 1080 × 1920. Gambar kecil tidak diperbesar agar tidak pecah.

## Isi repo

- `app.py` — web app dan pemrosesan gambar.
- `toolkit.py` — antarmuka perintah alternatif.
- `requirements.txt` — dependensi Python.
- `pyproject.toml` dan `.python-version` — menetapkan Python 3.12.
- `render.yaml` — konfigurasi deploy Render.
- `Start-App.bat` — launcher lokal Windows.

