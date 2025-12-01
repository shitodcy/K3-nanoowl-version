import os
import gc
import subprocess
import torch
from nanoowl.owl_predictor import OwlPredictor

# gunakan Patch 32 agar RAM muat dan tidak crash
MODEL_NAME = "google/owlvit-base-patch32"
ONNX_PATH = "data/owl_image_encoder_patch32.onnx"
ENGINE_PATH = "data/owl_image_encoder_patch32.engine"

def main():
    print("="*60)
    print("INSTALLER ENGINE (PATCH 32 - STABIL)")
    print("Tugas: Membuat file .engine agar kamera bisa jalan ringan")
    print("="*60)
    
    os.makedirs("data", exist_ok=True)

    # Cek apakah engine sudah ada?
    if os.path.exists(ENGINE_PATH):
        print("\n[INFO] Engine sudah ada! Tidak perlu install lagi.")
        print("Siap menjalankan kamera.")
        return

    # TAHAP 1: EXPORT ONNX
    if not os.path.exists(ONNX_PATH):
        print("\n[TAHAP 1/2] Export PyTorch ke ONNX...")
        print("Mohon tunggu sebentar...")
        
        # Bersihkan RAM sebelum mulai
        gc.collect()
        torch.cuda.empty_cache()

        try:
            predictor = OwlPredictor(MODEL_NAME)
            predictor.export_image_encoder_onnx(ONNX_PATH)
            
            # HAPUS MODEL DARI RAM AGAR HEMAT
            del predictor
            gc.collect()
            torch.cuda.empty_cache()
            print(">>> Sukses Export ONNX.")
            
        except Exception as e:
            print(f"[ERROR] Gagal Export: {e}")
            return
    else:
        print("[TAHAP 1/2] File ONNX sudah ada. Lanjut...")

    # TAHAP 2: BUILD ENGINE
    print("\n[TAHAP 2/2] Membangun TensorRT Engine...")
    print("Proses ini memakan waktu 5-10 menit. Kipas akan kencang.")
    
    cmd = [
        "/usr/src/tensorrt/bin/trtexec",
        f"--onnx={ONNX_PATH}",
        f"--saveEngine={ENGINE_PATH}",
        "--fp16",
        "--shapes=image:1x3x768x768",
        "--memPoolSize=workspace:1024",
        "--verbose"
    ]
    
    try:
        subprocess.check_call(cmd)
        print(">>> Sukses Build Engine!")
    except subprocess.CalledProcessError:
        print(">>> Gagal Build Engine.")
        return

    # TAHAP 3: CLEANUP
    if os.path.exists(ONNX_PATH):
        os.remove(ONNX_PATH)
        print(">>> File ONNX dihapus untuk menghemat ruang.")

    print("\n" + "="*60)
    print("INSTALASI SELESAI! ENGINE SIAP DIGUNAKAN.")
    print("="*60)

if __name__ == "__main__":
    main()
