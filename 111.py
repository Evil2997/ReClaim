from pathlib import Path

BASE_PATH = ""

PRINT_PATHS_ONLY = True
MAX_CHARS = 200_000


def safe_iter_files(base: Path):
    stack = [base]

    while stack:
        current = stack.pop()
        try:
            for entry in current.iterdir():
                try:
                    if entry.is_dir():
                        stack.append(entry)
                    elif entry.is_file():
                        yield entry
                except OSError as e:
                    print(f"⚠️ Skipped (access error/stat): {entry} -> {e}")
        except OSError as e:
            print(f"⚠️ Skipped (failed to open directory): {current} -> {e}")


def main():
    base = Path(BASE_PATH)

    if not BASE_PATH:
        print("❌ Specify the path in BASE_PATH")
        return
    if not base.exists():
        print("❌ Path does not exist")
        return
    if not base.is_dir():
        print("❌ This is not a folder")
        return

    print(f"🔎 Scanning: {base}\n")

    for file_path in safe_iter_files(base):
        if not file_path.suffix:
            continue

        print("=" * 80)
        print(f"📄 File: {file_path}")

        if PRINT_PATHS_ONLY:
            continue

        try:
            data = file_path.read_text(errors="ignore")
            if len(data) > MAX_CHARS:
                data = data[:MAX_CHARS] + "\n\n...[CUT]..."
            print("-" * 80)
            print(data)
        except OSError as e:
            print(f"⚠️ Failed to read file: {e}")
        except Exception as e:
            print(f"⚠️ Another read error: {e}")

    print("\n✅ Done")


if __name__ == "__main__":
    main()