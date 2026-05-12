import subprocess
from pathlib import Path


def run_photorec_interactive(image_path: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 60)
    print(" Starting PhotoRec (interactive mode)")
    print(" Recommended settings:")
    print("   • Select disk image →", image_path)
    print("   • Filesystem type → Other")
    print("   • Scan mode → Whole")
    print("   • Destination →", output_dir)
    print("=" * 60 + "\n")

    subprocess.run(
        ["photorec"],
        cwd=str(output_dir),
        check=False,
    )
