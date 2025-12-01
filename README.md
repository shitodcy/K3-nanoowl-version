# K3 Safety Detection System (NanoOWL) - Jetson Orin Nano

## 📋 Fitur Utama

  * **Deteksi APD:** Helm, Sepatu Safety, ID Card/Lanyard.
  * **Logika Hirarki:** Atribut hanya terdeteksi jika menempel pada manusia (bukan di lantai/meja).
  * **Anti-Ghosting:** Foto wajah pada ID Card tidak akan terdeteksi sebagai manusia.
  * **Penyimpanan Bukti:** Foto pelanggaran disimpan otomatis di folder `Pictures` host, dikelompokkan per tanggal.
  * **Unlimited Run:** Sistem berjalan non-stop dengan manajemen memori otomatis.
  * **One-Click Launcher:** Script otomatis untuk setup environment dan menjalankan aplikasi.

-----

## Prasyarat Perangkat Keras

1.  **NVIDIA Jetson Orin Nano** (JetPack 6.0 / L4T 36.x).
2.  **Webcam USB** (misal: Logitech C920/MX Brio).
3.  **Koneksi Internet** (Untuk pull docker image pertama kali).
4.  **Pendingin Aktif (Fan)** (Wajib, karena load AI tinggi).

-----

## 📂 Langkah 1: Struktur Folder

Agar sistem berjalan lancar, buatlah struktur folder seperti di bawah ini.

1.  Buat folder induk:
    ```bash
    mkdir -p ~/Documents/K3-nanoowl-version/nanoowl
    ```
2.  Clone repo `jetson-containers`:
    ```bash
    cd ~/Documents/K3-nanoowl-version
    git clone https://github.com/dusty-nv/jetson-containers
    ```

**Hasil Akhir Struktur Folder Anda harus seperti ini:**

```text
/home/jetson/Documents/K3-nanoowl-version/
├── jetson-containers/       (Folder hasil clone git)
├── nanoowl/                 (Folder script python kita)
│   ├── install.py           (Script untuk build engine)
│   └── k3-ai.py             (Script utama kamera)
└── setup_and_run.sh         (Script peluncur otomatis)
```

-----

## 📝 Langkah 2: File Script

Clone 3 file berikut di lokasi yang sesuai.

### 1\. File Installer ([install.py](https://github.com/Magang-API/K3-nanoowl-version/blob/main/install.py))

Script ini bertugas membangun "Otak" AI (TensorRT Engine) secara terpisah agar RAM tidak penuh.



### 2\. File Utama ([k3-ai.py](https://github.com/Magang-API/K3-nanoowl-version/blob/main/k3-ai.py))

Script ini adalah aplikasi kamera deteksi pelanggaran.

### 3\. File Launcher ([setup_and_run.sh](https://github.com/Magang-API/K3-nanoowl-version/blob/main/setup_and_run.sh))

Script "Satu Klik" untuk menjalankan semuanya.


-----

## Cara Menjalankan

1.  Beri izin eksekusi pada script launcher (hanya perlu sekali saja):

    ```bash
    chmod +x ~/Documents/K3-AI/setup_and_run.sh
    ```

2.  **Jalankan Aplikasi:**
    Buka terminal dan ketik:

    ```bash
    ~/Documents/K3-AI/setup_and_run.sh
    ```

3.  **Tunggu Prosesnya:**

      * **Pertama Kali Run:** Akan memakan waktu 5-10 menit untuk membuat Engine.
      * **Run Selanjutnya:** Langsung terbuka dalam hitungan detik.

4.  **Kontrol Keyboard:**

      * **`f`**: Tampilkan/Sembunyikan FPS.
      * **`q`**: Keluar aplikasi.

-----

## ❓ Troubleshooting

  * **Error Camera not found:** Cek kabel USB, atau ganti `CAMERA_INDEX = 1` di file `k3-ai.py`.
  * **Error Docker Permission:** Pastikan menjalankan script launcher dengan user yang punya akses sudo (script akan meminta password jika perlu).
  * **Gambar Patah-patah:** Pastikan Jetson dalam mode performa maksimal:
    ```bash
    sudo nvpmodel -m 0
    sudo jetson_clocks
    ```
