from flask import Flask, render_template_string, request
import socket, mmap, os, time, threading
from multiprocessing import shared_memory, Process

app = Flask(__name__)

PORT_NORMAL = 6000
PORT_MMAP = 6001
SHM_NAME = "demo_shared_mem"

HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>Benchmark File Transfer</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body class="bg-gray-100 flex flex-col items-center justify-center min-h-screen">
  <div class="bg-white p-8 rounded-2xl shadow-lg w-full max-w-lg">
    <h1 class="text-2xl font-bold text-blue-600 text-center mb-6">🚀 File Transfer Benchmark</h1>
    <form action="/run" method="post" enctype="multipart/form-data" class="space-y-4">
      <input type="file" name="file" required class="w-full border border-gray-300 rounded-lg p-2">
      <button type="submit" class="w-full bg-blue-500 text-white py-2 rounded-lg hover:bg-blue-600">
        Chạy Benchmark
      </button>
    </form>
    {% if result %}
    <div class="mt-6 bg-gray-50 p-4 rounded-lg text-center">
      <h2 class="text-lg font-semibold mb-2">📊 Kết quả:</h2>
      <p>⚙️ Truyền thống: <b>{{ result.normal }}s</b></p>
      <p>🚀 Memory-Mapped + Shared Memory: <b>{{ result.mmap }}s</b></p>
      <p class="mt-2 text-green-700 font-semibold">💡 Nhanh hơn: {{ result.speedup }}x</p>
      <canvas id="chart" class="mt-4"></canvas>
      <script>
        const ctx = document.getElementById('chart').getContext('2d');
        new Chart(ctx, {
          type: 'bar',
          data: {
            labels: ['Truyền thống', 'Memory-Mapped + Shared Memory'],
            datasets: [{
              label: 'Thời gian (giây)',
              data: [{{ result.normal }}, {{ result.mmap }}],
              backgroundColor: ['#60a5fa', '#34d399']
            }]
          },
          options: {
            scales: { y: { beginAtZero: true } }
          }
        });
      </script>
    </div>
    {% endif %}
  </div>
</body>
</html>
"""

# -----------------------------
# Hàm server truyền thống
# -----------------------------
def server_normal(FILE):
    s = socket.socket()
    s.bind(("localhost", PORT_NORMAL))
    s.listen(1)
    conn, _ = s.accept()
    start = time.time()

    with open(FILE, "rb") as f:
        while chunk := f.read(8192):
            conn.sendall(chunk)

    conn.close()
    s.close()
    return time.time() - start

# -----------------------------
# Hàm server mmap + shared_memory
# -----------------------------
def producer(FILE):
    size = os.path.getsize(FILE)
    shm = shared_memory.SharedMemory(name=SHM_NAME, create=True, size=size)
    with open(FILE, "r+b") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        shm.buf[:size] = mm[:]
        mm.close()
    time.sleep(5)
    shm.close()
    shm.unlink()

def consumer():
    time.sleep(1)
    shm = shared_memory.SharedMemory(name=SHM_NAME)
    s = socket.socket()
    s.bind(("localhost", PORT_MMAP))
    s.listen(1)
    conn, _ = s.accept()
    start = time.time()
    conn.sendall(shm.buf)
    conn.close()
    s.close()
    shm.close()
    return time.time() - start

def server_mmap_shared(FILE):
    p1 = Process(target=producer, args=(FILE,))
    p2 = Process(target=consumer)
    p1.start()
    p2.start()
    p1.join()
    p2.join()

# -----------------------------
# Client tải file
# -----------------------------
def client(port):
    s = socket.socket()
    s.connect(("localhost", port))
    start = time.time()
    data_size = 0
    while chunk := s.recv(8192):
        data_size += len(chunk)
    s.close()
    return time.time() - start

# -----------------------------
# Chạy benchmark
# -----------------------------
def benchmark(file_path):
    import threading
    # Normal
    t1 = threading.Thread(target=server_normal, args=(file_path,))
    t1.start()
    time.sleep(1)
    normal_time = client(PORT_NORMAL)
    t1.join()

    # mmap + shared memory
    t2 = threading.Thread(target=server_mmap_shared, args=(file_path,))
    t2.start()
    time.sleep(1)
    mmap_time = client(PORT_MMAP)
    t2.join()

    return normal_time, mmap_time

# -----------------------------
# Flask routes
# -----------------------------
@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML)

@app.route("/run", methods=["POST"])
def run():
    file = request.files["file"]
    temp_path = os.path.join("uploads", file.filename)
    os.makedirs("uploads", exist_ok=True)
    file.save(temp_path)

    normal_time, mmap_time = benchmark(temp_path)
    os.remove(temp_path)

    result = {
        "normal": round(normal_time, 3),
        "mmap": round(mmap_time, 3),
        "speedup": round(normal_time / mmap_time, 2) if mmap_time > 0 else "∞"
    }
    return render_template_string(HTML, result=result)

# -----------------------------
if __name__ == "__main__":
    print("🚀 Flask server running at http://127.0.0.1:5000")
    app.run(debug=True)
