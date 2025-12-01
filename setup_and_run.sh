#!/bin/bash

echo "=== [1/5] Memeriksa Konfigurasi Docker Daemon ==="
if ! sudo grep -q "nvidia-container-runtime" /etc/docker/daemon.json 2>/dev/null; then
    echo "Konfigurasi Docker belum sesuai. Memperbaiki..."
    sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
    "runtimes": {
        "nvidia": {
            "path": "nvidia-container-runtime",
            "runtimeArgs": []
        }
    },
    "default-runtime": "nvidia"
}
EOF
    sudo systemctl daemon-reload
    sudo systemctl restart docker
    echo "Docker Daemon direstart."
else
    echo "Konfigurasi Docker sudah benar."
fi

echo "=== [2/5] Mengatur Swap Memory (8GB) ==="
if [ ! -f /swapfile ]; then
    echo "Membuat Swap File 8GB..."
    sudo systemctl disable --now nvzramconfig
    sudo swapoff -a
    sudo fallocate -l 8G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo "Swap berhasil dibuat."
else
    sudo swapon /swapfile 2>/dev/null
    echo "Swap File sudah ada dan diaktifkan."
fi

echo "=== [3/5] Membuka Akses Tampilan (X11) ==="
xhost +

echo "=== [4/5] Menyiapkan Lingkungan Docker ==="
CONTAINER_DIR="/home/jetson/Documents/jetson-containers"

if [ -d "$CONTAINER_DIR" ]; then
    cd "$CONTAINER_DIR"
    echo "Masuk ke direktori: $(pwd)"
else
    echo "ERROR: Folder $CONTAINER_DIR tidak ditemukan!"
    exit 1
fi

echo "=== [5/5] MENJALANKAN DOCKER & SCRIPT AI ==="

sudo ./run.sh \
  --workdir=/app \
  --volume /home/jetson/Documents/nanoowl:/app/nanoowl_local \
  --volume /home/jetson/Pictures:/home/jetson/Pictures \
  --env DISPLAY=$DISPLAY \
  dustynv/nanoowl:r36.4.0 \
  bash -c "cd /app/nanoowl_local && echo '--- Memulai Build/Cek Engine ---' && python3 install.py && echo '--- Memulai AI Detection ---' && python3 k3-ai.py"
