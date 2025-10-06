import os

ROOT = os.path.dirname(os.path.abspath(__file__))

def find_null_bytes(start_dir: str):
    bad_files = []
    for dirpath, _, filenames in os.walk(start_dir):
        for name in filenames:
            if not name.endswith('.py'):
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, 'rb') as f:
                    data = f.read()
                if b"\x00" in data:
                    bad_files.append(path)
            except Exception as e:
                print(f"ERR reading {path}: {e}")
    return bad_files

if __name__ == '__main__':
    bad = find_null_bytes(ROOT)
    print('BAD_FILES_COUNT', len(bad))
    for p in bad:
        print(p)


