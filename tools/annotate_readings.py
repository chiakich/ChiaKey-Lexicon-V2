# Annotate sentences with readings using g2pW, one process, no worker processes.
#   annotate_readings.py TEXT OUT.jsonl MAX_LINES SEED [THREADS]
# TEXT: one sentence per line, or TSV with the text in the last column.
# OUT holds corpus text: keep it beside the corpus, never in a repository.
#
# g2pW replaces num_workers=0 with its default of 2, and on macOS every call
# then leaves worker and torch_shm_manager processes behind (924 of them took
# a 24 GB Mac down). The attribute is therefore set after construction, and the
# run stops itself if any such process appears.
import sys, os, json, random, re, time, subprocess
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import onnxruntime
onnxruntime.disable_telemetry_events()
from g2pw import G2PWConverter

def strays():
    # macOS pgrep has no -c; count our own children too
    shm = subprocess.run(['pgrep', '-x', 'torch_shm_manager'], capture_output=True, text=True).stdout.split()
    kids = subprocess.run(['pgrep', '-P', str(os.getpid())], capture_output=True, text=True).stdout.split()
    return len(shm) + max(len(kids) - 1, 0)      # minus the pgrep that is running right now

def main():
    src, out, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    threads = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    here = os.path.dirname(os.path.abspath(__file__))
    model = os.path.join(here, '..', 'data', 'g2p', 'G2PWModel') + '/'
    lines = set()
    for l in open(src, encoding='utf-8', errors='ignore'):
        l = l.rstrip('\n').split('\t')[-1].strip()
        if 4 <= len(l) <= 60 and re.search(r'[一-鿿]{3}', l) and 'http' not in l: lines.add(l)
    lines = sorted(lines); random.Random(seed).shuffle(lines); lines = lines[:n]
    done = 0
    if os.path.exists(out):                      # resume: keep finished lines
        done = sum(1 for _ in open(out, encoding='utf-8'))
    conv = G2PWConverter(model_dir=model, style='bopomofo', batch_size=64)
    conv.num_workers = 0
    opt = onnxruntime.SessionOptions()
    opt.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
    opt.intra_op_num_threads = threads
    conv.session_g2pw = onnxruntime.InferenceSession(os.path.join(model, 'g2pw.onnx'), sess_options=opt, providers=['CPUExecutionProvider'])
    base = strays(); t = time.time(); chars = 0
    with open(out, 'a', encoding='utf-8') as f:
        for i in range(done, len(lines), 256):
            chunk = lines[i:i+256]
            for s, r in zip(chunk, conv(chunk)): f.write(json.dumps([s, r], ensure_ascii=False) + '\n')
            f.flush(); chars += sum(len(s) for s in chunk)
            now = strays()
            print(i + len(chunk), len(lines), chars, round(time.time() - t), 'strays', now, flush=True)
            if now > base: print('STOP: stray torch processes appeared', flush=True); sys.exit(3)

if __name__ == "__main__": main()
