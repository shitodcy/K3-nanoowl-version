import cv2
import numpy as np
import time
import os
import datetime
import threading
import queue
import subprocess
import gc
from PIL import Image
from nanoowl.owl_predictor import OwlPredictor

# KONFIGURASI 
MODEL_NAME = "google/owlvit-base-patch32"
ENGINE_PATH = "data/owl_image_encoder_patch32.engine"
ONNX_PATH = "data/owl_image_encoder_patch32.onnx"
CAMERA_INDEX = 0
CONF_THRESHOLD = 0.08
SKIP_FRAMES = 3 
WINDOW_NAME = "K3 Safety Monitor"
PROMPTS = [
    "a real person or construction worker",                  
    "an industrial hard hat safety helmet",                  
    "black leather safety work boots",                       
    "an identification card badge hanging on a neck lanyard strap" 
]
SAVE_DIR_ROOT = "/home/jetson/Pictures/hasil_pelanggaran"
MIN_PERSON_HEIGHT, MAX_PERSON_HEIGHT = 60, 450
TARGET_WIDTH, TARGET_HEIGHT = 494, 480
JPEG_QUALITY, IGNORE_TIME_LIMIT = 80, 60 

# AUTO-BUILD
def build_engine_if_missing():
    if os.path.exists(ENGINE_PATH): return True
    print("Building Engine (wait ~10m)..."); os.makedirs("data", exist_ok=True)
    try:
        if not os.path.exists(ONNX_PATH):
            p = OwlPredictor(MODEL_NAME); p.export_image_encoder_onnx(ONNX_PATH); del p; gc.collect()
        subprocess.check_call(["/usr/src/tensorrt/bin/trtexec", f"--onnx={ONNX_PATH}", f"--saveEngine={ENGINE_PATH}", "--fp16", "--shapes=image:1x3x768x768", "--memPoolSize=workspace:1024"])
        if os.path.exists(ONNX_PATH): os.remove(ONNX_PATH)
        return True
    except: return False

#  WORKER THREAD
save_queue = queue.Queue(maxsize=100)
def worker_saver():
    while True:
        try:
            task = save_queue.get()
            if task is None: break
            frame, box, pid, violations = task
            x1, y1, x2, y2 = map(int, box)
            h, w = frame.shape[:2]
            pad_w, pad_h = int((x2-x1)*0.3), int((y2-y1)*0.3)
            x1, y1 = max(0, x1-pad_w), max(0, y1-pad_h)
            x2, y2 = min(w, x2+pad_w), min(h, y2+pad_h)
            
            if (x2-x1) > 80:
                final = cv2.resize(frame[y1:y2, x1:x2], (TARGET_WIDTH, TARGET_HEIGHT), interpolation=cv2.INTER_AREA)
                path = os.path.join(SAVE_DIR_ROOT, datetime.datetime.now().strftime("%Y-%m-%d"))
                os.makedirs(path, exist_ok=True)
                fname = f"{path}/ID{pid}_{'_'.join(violations)}_{datetime.datetime.now().strftime('%H%M%S')}.jpg"
                cv2.imwrite(fname, final, [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY])
                print(f" [SAVE] ID {pid}")
            save_queue.task_done()
        except: pass
threading.Thread(target=worker_saver, daemon=True).start()

# HELPERS
def get_iou(boxA, boxB):
    xA, yA = max(boxA[0], boxB[0]), max(boxA[1], boxB[1])
    xB, yB = min(boxA[2], boxB[2]), min(boxA[3], boxB[3])
    inter = max(0, xB-xA) * max(0, yB-yA)
    return inter / float(((boxA[2]-boxA[0])*(boxA[3]-boxA[1])) + ((boxB[2]-boxB[0])*(boxB[3]-boxB[1])) - inter + 1e-6)

def is_inside(i, o):
    cx, cy = (i[0]+i[2])/2, (i[1]+i[3])/2
    return (o[0]-10 < cx < o[2]+10) and (o[1]-10 < cy < o[3]+10)

# MAIN
def main():
    if not build_engine_if_missing(): return
    try: os.makedirs(SAVE_DIR_ROOT, exist_ok=True); os.system(f"chmod 777 {SAVE_DIR_ROOT}")
    except: pass
    
    predictor = OwlPredictor(MODEL_NAME, image_encoder_engine=ENGINE_PATH)
    text_enc = predictor.encode_text(PROMPTS)
    
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    
    trackers, pid_cnt, fc, fps, prev_time, show_fps = {}, 0, 0, 0, 0, True
    cached_res = ([], [])

    print("SYSTEM READY. Press 'q' to exit.")
    while True:
        ret, frame = cap.read()
        if not ret: time.sleep(1); cap.open(CAMERA_INDEX); continue
        
        fc += 1; curr = time.time()
        if prev_time: fps = 1/(curr-prev_time)
        prev_time = curr

        if fc % SKIP_FRAMES == 0:
            out = predictor.predict(image=Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), text=PROMPTS, text_encodings=text_enc, threshold=CONF_THRESHOLD, pad_square=False)
            raw_p, raw_i = [], []
            for i in range(len(out.boxes)):
                (raw_p if out.labels[i] == 0 else raw_i).append(out.boxes[i] if out.labels[i]==0 else {'box': out.boxes[i], 'label': out.labels[i]})
            
            cached_res = ([p for p in raw_p if MIN_PERSON_HEIGHT < (p[3]-p[1]) < MAX_PERSON_HEIGHT and not any(i['label']==3 and is_inside(p, i['box']) for i in raw_i)], raw_i)

        persons, items = cached_res
        curr_violators = []
        stat_aman, stat_pelanggar = 0, 0

        for p in persons:
            px = list(map(int, p))
            has = {1: False, 2: False, 3: False}
            for i in items:
                if is_inside(p, i['box']):
                    has[i['label']] = True
                    bx = list(map(int, i['box']))
                    cv2.rectangle(frame, (bx[0], bx[1]), (bx[2], bx[3]), (0,255,255) if i['label']==1 else (255,0,0) if i['label']==2 else (255,255,255), 1)
            
            v = [k for k,v in { "No_Helmet": has[1], "No_Boots": has[2], "No_ID": has[3] }.items() if not v]
            color = (0,255,0) if not v else (0,0,255) if len(v)==3 else (0,165,255)
            status = "AMAN" if not v else "PELANGGAR"
            if not v: stat_aman += 1
            else: stat_pelanggar += 1; curr_violators.append({'box': p, 'v': set(v)})
            
            cv2.rectangle(frame, (px[0], px[1]), (px[2], px[3]), color, 2)
            cv2.putText(frame, status, (px[0], px[1]-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        if fc % SKIP_FRAMES == 0:
            for pid in list(trackers): trackers[pid]['miss'] += 1
            for cv in curr_violators:
                mid, best = None, 0
                for pid, t in trackers.items():
                    iou = get_iou(cv['box'], t['box'])
                    if iou > 0.3 and iou > best: best, mid = iou, pid
                
                if mid:
                    trackers[mid].update({'box': cv['box'], 'miss': 0})
                    if (time.time() - trackers[mid]['start']) < IGNORE_TIME_LIMIT:
                        if (cv['v'] - trackers[mid]['v']) and not trackers[mid]['cap']:
                            trackers[mid].update({'cap': True, 'v': cv['v']})
                            if not save_queue.full(): save_queue.put((frame.copy(), cv['box'], mid, cv['v']))
                else:
                    pid_cnt += 1
                    trackers[pid_cnt] = {'box': cv['box'], 'v': cv['v'], 'miss': 0, 'cap': True, 'start': time.time()}
                    if not save_queue.full(): save_queue.put((frame.copy(), cv['box'], pid_cnt, cv['v']))
            trackers = {k:v for k,v in trackers.items() if v['miss'] <= 15}

        cv2.rectangle(frame, (0,0), (200,80), (0,0,0), -1)
        cv2.putText(frame, f"Aman: {stat_aman}", (10,30), 0, 0.6, (0,255,0), 2)
        cv2.putText(frame, f"Pelanggar: {stat_pelanggar}", (10,60), 0, 0.6, (0,165,255), 2)
        if show_fps: cv2.putText(frame, f"FPS: {int(fps)}", (10,90), 0, 0.6, (255,255,0), 2)
        
        try: cv2.imshow(WINDOW_NAME, frame)
        except: cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL); cv2.imshow(WINDOW_NAME, frame)
        
        k = cv2.waitKey(1) & 0xFF
        if k == ord('f'): show_fps = not show_fps
        if k == ord('q'): break

    cap.release(); cv2.destroyAllWindows()

if __name__ == "__main__": main()
