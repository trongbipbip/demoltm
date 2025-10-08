import socket, mmap, os, time
from multiprocessing import shared_memory, Process

FILE = "largefile.txt"
PORT_NORMAL = 6000
PORT_MMAP = 6001
SHM_NAME = "demo_shared_mem"

# -----------------------------
# Step 1. Tạo file test lớn
# -----------------------------
def create_file():
    if not os.path.exists(FILE):
        print("📝 Creating test file (~100MB)...")
        with open(FILE, "w") as f:
            for i in range(10_000_00):
                f.write(f"Line {i} - Hello memory mapping demo\n")
        print("✅ File created.")
    else:
        print("📂 File already exists.")

# -----------------------------
# Step 2. Server đọc file truyền thống
# -----------------------------
def server_normal():
    s = socket.socket()
    s.bind(("localhost", PORT_NORMAL))
    s.listen(1)
    print(f"📡 [Normal] Waiting on port {PORT_NORMAL} ...")

    conn, _ = s.accept()
    start = time.time()

    with open(FILE, "rb") as f:
        while chunk := f.read(8192):
            conn.sendall(chunk)

    conn.close()
    s.close()
    print(f"✅ [Normal] Sent file in {time.time() - start:.2f}s")

# -----------------------------
# Step 3. Server dùng mmap + shared_memory
# -----------------------------
def producer():
    size = os.path.getsize(FILE)
    shm = shared_memory.SharedMemory(name=SHM_NAME, create=True, size=size)
    print(f"📦 Shared memory created ({size/1_000_000:.2f}MB)")

    with open(FILE, "r+b") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        shm.buf[:size] = mm[:]
        mm.close()
    print("✅ Data loaded to shared memory.")
    time.sleep(10)
    shm.close()
    shm.unlink()

def consumer():
    time.sleep(1)
    shm = shared_memory.SharedMemory(name=SHM_NAME)
    s = socket.socket()
    s.bind(("localhost", PORT_MMAP))
    s.listen(1)
    print(f"📡 [mmap] Waiting on port {PORT_MMAP} ...")

    conn, _ = s.accept()
    start = time.time()
    conn.sendall(shm.buf)
    conn.close()
    s.close()
    print(f"✅ [mmap] Sent via shared memory in {time.time() - start:.2f}s")
    shm.close()

def server_mmap_shared():
    p1 = Process(target=producer)
    p2 = Process(target=consumer)
    p1.start()
    p2.start()
    p1.join()
    p2.join()

# -----------------------------
# Step 4. Client tải file
# -----------------------------
def client(port):
    s = socket.socket()
    s.connect(("localhost", port))
    start = time.time()
    data_size = 0
    while chunk := s.recv(8192):
        data_size += len(chunk)
    s.close()
    duration = time.time() - start
    print(f"📥 Received {data_size/1_000_000:.2f} MB in {duration:.2f}s")
    return duration

# -----------------------------
# Step 5. Chạy benchmark
# -----------------------------
def benchmark():
    import threading

    print("\n🚀 Starting benchmark...\n")

    # Normal method
    t1 = threading.Thread(target=server_normal)
    t1.start()
    time.sleep(1)
    normal_time = client(PORT_NORMAL)
    t1.join()

    # mmap + shared memory
    t2 = threading.Thread(target=server_mmap_shared)
    t2.start()
    time.sleep(1)
    mmap_time = client(PORT_MMAP)
    t2.join()

    print("\n📊 Benchmark Results:")
    print(f"  ⚙️  Normal read():        {normal_time:.2f}s")
    print(f"  🚀 mmap + shared_memory: {mmap_time:.2f}s")
    print(f"  💡 Speedup: {normal_time / mmap_time:.2f}x faster\n")

# -----------------------------
if __name__ == "__main__":
    create_file()
    benchmark()
